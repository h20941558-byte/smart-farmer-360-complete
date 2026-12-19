import os
import sys
import logging
from functools import lru_cache
from pathlib import Path

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from huggingface_hub import snapshot_download
from PIL import Image, UnidentifiedImageError

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("smart-farmer")

APP_DIR = Path(__file__).resolve().parent
MODEL_ID = os.getenv("HF_MODEL_ID", "sarang-sketch/sarox-agriDetect")
MODEL_REVISION = os.getenv("HF_MODEL_REVISION")  # optional pinned commit
MAX_BYTES = 12 * 1024 * 1024

app = FastAPI(
    title="SMART FARMER 360 AI API",
    description="REST API for crop/plant health assessment using Sarox AgriDetector ONNX model.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "*").split(","),
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory=str(APP_DIR / "static")), name="static")


@lru_cache(maxsize=1)
def get_model():
    """Download the public ONNX model files once, then load the author's inference pipeline."""
    kwargs = {
        "repo_id": MODEL_ID,
        "allow_patterns": [
            "model.onnx",
            "inference.py",
            "config.json",
            "class_names.json",
        ],
    }
    if MODEL_REVISION:
        kwargs["revision"] = MODEL_REVISION

    model_dir = Path(snapshot_download(**kwargs))
    if str(model_dir) not in sys.path:
        sys.path.insert(0, str(model_dir))

    try:
        from inference import load_model
    except Exception as exc:
        raise RuntimeError(f"Could not import model inference.py: {exc}") from exc

    model = load_model(str(model_dir))
    return model


@app.get("/", response_class=HTMLResponse)
def home():
    return (APP_DIR / "static" / "index.html").read_text(encoding="utf-8")


@app.get("/health")
def health():
    return {
        "success": True,
        "service": "SMART FARMER 360 AI API",
        "model": MODEL_ID,
        "model_loaded": get_model.cache_info().currsize > 0,
    }


@app.get("/model-info")
def model_info():
    return {
        "model": MODEL_ID,
        "type": "ONNX image classification",
        "supported_crops_from_model_card": [
            "apple", "banana", "bell pepper", "blueberry", "brinjal/eggplant",
            "cashew", "cassava", "cherry", "chilli", "citrus", "coconut",
            "cotton", "grape", "groundnut", "maize", "mango", "peach",
            "potato", "raspberry", "rice", "soybean", "squash",
            "strawberry", "sugarcane", "tomato", "wheat"
        ],
        "note": "The model only recognizes its trained classes. A model result is not a substitute for local agricultural expert advice."
    }


def safe_advice(result, language):
    """General, low-risk care guidance only; no pesticide names or dosages."""
    is_tamil = language.lower().startswith("ta")
    status = str(result.get("status", "")).lower()
    healthy = result.get("is_healthy")

    if status in ("unknown", "uncertain", "inconsistent") or healthy is None:
        if is_tamil:
            return [
                "இந்தப் படத்தில் நோயை உறுதியாகக் கண்டறிய முடியவில்லை.",
                "இலை இருபுறமும் தெளிவாகத் தெரியும் வகையில் பகல் வெளிச்சத்தில் மீண்டும் படம் எடுக்கவும்.",
                "பாதிக்கப்பட்ட செடியையும் ஆரோக்கியமான செடியையும் ஒப்பிட்டு பாருங்கள்.",
                "உறுதி செய்ய அருகிலுள்ள வேளாண்மை அலுவலர் அல்லது வேளாண் நிபுணரை அணுகவும்."
            ]
        return [
            "The image does not support a reliable diagnosis.",
            "Retake a clear photo of both sides of the leaf in daylight.",
            "Compare affected plants with healthy plants nearby.",
            "Consult a local agricultural extension officer for confirmation."
        ]

    if healthy:
        if is_tamil:
            return [
                "இந்தப் படம் ஆரோக்கியமான தாவரத்துடன் பொருந்துகிறது.",
                "வழக்கமான வயல் கண்காணிப்பைத் தொடரவும்.",
                "நீர்ப்பாசனம் மற்றும் வயல் சுத்தத்தை சரியாக பராமரிக்கவும்."
            ]
        return [
            "The image is classified as likely healthy.",
            "Continue regular field monitoring.",
            "Maintain appropriate irrigation and field hygiene."
        ]

    if is_tamil:
        return [
            "பாதிக்கப்பட்ட செடிகளைத் தொடர்ந்து கண்காணித்து, அறிகுறிகள் பரவுகிறதா கவனிக்கவும்.",
            "மிகவும் பாதிக்கப்பட்ட இலைகள் அல்லது தாவரப் பகுதிகளை பாதுகாப்பாக அகற்றி வயலுக்கு வெளியே நிர்வகிக்கவும்.",
            "இலைகள் நீண்ட நேரம் ஈரமாக இருப்பதைத் தவிர்த்து, சரியான இடைவெளி மற்றும் காற்றோட்டத்தைப் பராமரிக்கவும்.",
            "மருந்து அல்லது உரம் பயன்படுத்துவதற்கு முன் உள்ளூர் வேளாண்மை நிபுணரிடம் நோயை உறுதிப்படுத்தவும்."
        ]
    return [
        "Monitor affected plants and check whether symptoms are spreading.",
        "Remove severely affected plant parts where appropriate and dispose of them safely.",
        "Avoid prolonged leaf wetness and maintain suitable spacing and airflow.",
        "Confirm the diagnosis with a local agricultural expert before applying chemicals or fertilizers."
    ]


@app.post("/predict")
async def predict(
    file: UploadFile = File(...),
    language: str = Form("ta"),
):
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=415, detail="Please upload an image file.")

    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="The uploaded image is empty.")
    if len(raw) > MAX_BYTES:
        raise HTTPException(status_code=413, detail="Image is too large. Maximum size is 12 MB.")

    try:
        image = Image.open(__import__("io").BytesIO(raw))
        image.verify()
        image = Image.open(__import__("io").BytesIO(raw)).convert("RGB")
    except (UnidentifiedImageError, OSError, ValueError):
        raise HTTPException(status_code=400, detail="Invalid or unreadable image.")

    try:
        model = get_model()
        from inference import predict_image
        result = predict_image(image, model)
    except Exception as exc:
        log.exception("Prediction failed")
        raise HTTPException(
            status_code=503,
            detail="AI model is temporarily unavailable. Please retry later."
        ) from exc

    if not isinstance(result, dict):
        raise HTTPException(status_code=502, detail="Unexpected response from AI model.")

    result["advice"] = safe_advice(result, language)
    result["language"] = "ta" if language.lower().startswith("ta") else "en"
    result["model"] = MODEL_ID
    result["disclaimer"] = (
        "AI result is an initial screening, not a confirmed diagnosis. "
        "Confirm with a local agricultural expert before treatment."
    )
    return {"success": True, "result": result}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=int(os.getenv("PORT", "8000")))
