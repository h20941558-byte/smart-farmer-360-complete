import base64
import os

import httpx
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image, UnidentifiedImageError
from io import BytesIO

APP_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(APP_DIR, "static")
PLANT_ID_URL = "https://plant.id/api/v3/health_assessment"
MAX_IMAGE_BYTES = 10 * 1024 * 1024
ALLOWED_CROPS = {
    "paddy", "black_gram", "tomato", "brinjal",
    "snake_gourd", "bottle_gourd", "okra", "groundnut"
}

app = FastAPI(title="SMART FARMER 360 API", version="1.0.0")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

@app.get("/")
async def home():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))

@app.get("/api/health")
async def health():
    return {"success": True, "service": "SMART FARMER 360", "plant_id_configured": bool(os.getenv("PLANT_ID_API_KEY"))}


def clean_disease(item: dict) -> dict:
    details = item.get("details") or {}
    treatment = details.get("treatment") or {}
    return {
        "name": details.get("local_name") or item.get("name") or "Unknown health issue",
        "scientific_name": item.get("name"),
        "probability": float(item.get("probability") or 0),
        "description": details.get("description") or "",
        "cause": details.get("cause") or "",
        "prevention": treatment.get("prevention") or [],
        "biological": treatment.get("biological") or [],
        "chemical": treatment.get("chemical") or [],
    }

@app.post("/api/diagnose")
async def diagnose(
    file: UploadFile = File(...),
    crop: str = Form(...),
    language: str = Form("ta"),
):
    if crop not in ALLOWED_CROPS:
        raise HTTPException(status_code=400, detail="Unsupported crop selection.")
    api_key = os.getenv("PLANT_ID_API_KEY", "").strip()
    if not api_key:
        raise HTTPException(status_code=503, detail="Plant.id API key is not configured. Add PLANT_ID_API_KEY in Render Environment.")
    content_type = (file.content_type or "").lower()
    if not content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Please upload an image file.")
    raw = await file.read(MAX_IMAGE_BYTES + 1)
    if not raw:
        raise HTTPException(status_code=400, detail="Uploaded image is empty.")
    if len(raw) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="Image must be 10 MB or smaller.")
    try:
        img = Image.open(BytesIO(raw))
        img.verify()
    except (UnidentifiedImageError, OSError, ValueError):
        raise HTTPException(status_code=400, detail="The uploaded file is not a valid image.")

    encoded = base64.b64encode(raw).decode("ascii")
    headers = {"Api-Key": api_key, "Content-Type": "application/json"}
    params = {"details": "local_name,description,treatment,cause", "language": "ta" if language == "ta" else "en"}
    body = {"images": [encoded], "similar_images": False}
    timeout = httpx.Timeout(90.0, connect=20.0)
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            upstream = await client.post(PLANT_ID_URL, headers=headers, params=params, json=body)
            # Tamil may not be available for every detail; retry in English instead of failing diagnosis.
            if upstream.status_code >= 400 and language == "ta":
                params["language"] = "en"
                upstream = await client.post(PLANT_ID_URL, headers=headers, params=params, json=body)
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="Plant.id took too long to respond. Please retry with a smaller, clear image.")
    except httpx.RequestError:
        raise HTTPException(status_code=502, detail="Could not connect to Plant.id. Please retry later.")

    if upstream.status_code >= 400:
        try:
            error_data = upstream.json()
        except Exception:
            error_data = {"error": upstream.text[:500]}
        if upstream.status_code in (401, 403):
            raise HTTPException(status_code=502, detail="Plant.id rejected the API key. Check the PLANT_ID_API_KEY value in Render.")
        if upstream.status_code == 429:
            raise HTTPException(status_code=429, detail="Plant.id usage limit or credits may be exhausted. Check your Kindwise dashboard.")
        raise HTTPException(status_code=502, detail={"message": "Plant.id API request failed", "provider_status": upstream.status_code, "provider_error": error_data})

    try:
        data = upstream.json()
    except ValueError:
        raise HTTPException(status_code=502, detail="Plant.id returned an unreadable response.")
    result = data.get("result") or {}
    plant_check = result.get("is_plant") or {}
    if plant_check.get("binary") is False:
        return {"success": True, "status": "not_a_plant", "message": ("இந்தப் படத்தில் தாவரம் தெளிவாகத் தெரியவில்லை. இலையின் தெளிவான படத்தைப் பதிவேற்றவும்." if language == "ta" else "The image does not appear to contain a plant. Upload a clear leaf photo."), "diseases": [], "top_confidence": plant_check.get("probability")}

    health = result.get("is_healthy") or {}
    suggestions = result.get("disease", {}).get("suggestions", []) or []
    diseases = [clean_disease(x) for x in suggestions[:3]]
    top = diseases[0]["probability"] if diseases else 0

    if health.get("binary") is True:
        status = "healthy"
        message = ("Plant.id ஆய்வின்படி பயிர் ஆரோக்கியமாக இருக்கலாம்." if language == "ta" else "Plant.id assessment indicates that the plant appears healthy.")
    elif diseases:
        status = "disease_detected"
        message = ("Plant.id சில சாத்தியமான நோய் அறிகுறிகளை வழங்கியுள்ளது. சிகிச்சைக்கு முன் வேளாண்மை நிபுணரிடம் உறுதி செய்யவும்." if language == "ta" else "Potential health issues returned by Plant.id. Confirm with a local agricultural expert before treatment.")
    else:
        status = "uncertain"
        message = ("நம்பகமான நோய் முடிவு கிடைக்கவில்லை. தெளிவான புதிய படத்தைப் பதிவேற்றவும் அல்லது வேளாண்மை நிபுணரை அணுகவும்." if language == "ta" else "The image did not produce a reliable disease suggestion. Try another clear photo or consult an agricultural expert.")

    return {
        "success": True,
        "status": status,
        "crop_selected": crop,
        "message": message,
        "top_confidence": top if diseases else health.get("probability"),
        "is_healthy_probability": health.get("probability"),
        "diseases": diseases,
        "provider": "Plant.id API v3",
        "provider_status": data.get("status"),
        "language_requested": language,
    }

