SMART FARMER 360 – SAROX AGRI AI REST API
=========================================

இந்த project-ல் Sarox AgriDetector ONNX model-ஐ Hugging Face Hub-லிருந்து
download செய்து Render backend-ல் இயக்குகிறோம். இது Hugging Face hosted
Inference API அல்ல; நமது FastAPI REST endpoint மூலம் AI prediction கிடைக்கும்.
Hugging Face account/token தேவையில்லை, ஏனெனில் model repository public.

முக்கிய கோப்புகள்:
- main.py              FastAPI backend + /predict endpoint
- static/index.html    Mobile-friendly Tamil/English demo frontend
- requirements.txt     Python dependencies
- render.yaml          Render deployment settings

GitHub-ல் upload:
1. இந்த ZIP-ஐ extract செய்யவும்.
2. உள்ளே உள்ள கோப்புகளை repository ROOT-ல் upload செய்யவும்.
3. __pycache__ இருந்தால் upload செய்ய வேண்டாம்.
4. Commit changes.

Render:
1. New + > Web Service
2. புதிய GitHub repository connect செய்யவும்.
3. Runtime: Python
4. Build command: pip install -r requirements.txt
5. Start command: uvicorn main:app --host 0.0.0.0 --port $PORT
6. Deploy செய்யவும்.

முதல் prediction நேரத்தில் Hugging Face-லிருந்து சுமார் 20 MB model மற்றும்
inference files download ஆகும். முதல் request சில நேரம் எடுக்கலாம்.
Render free service sleep/restart ஆகலாம்; அப்போது model மீண்டும் download ஆகலாம்.

API:
GET  /health
GET  /model-info
POST /predict
POST /predict multipart form fields:
  file=<image file>
  language=ta or en

Swagger:
https://YOUR-RENDER-URL/docs

முக்கிய crop coverage:
Model card-ல் rice, tomato, brinjal/eggplant, groundnut உள்ளிட்ட 26 crops
பட்டியலிடப்பட்டுள்ளன. உளுந்து, புடலங்காய், சுரைக்காய், வெண்டைக்காய் ஆகியவை
தனி trained crop labels ஆக உறுதி செய்யப்படவில்லை. இவற்றுக்கு prediction
கட்டாயப்படுத்த வேண்டாம்.

பாதுகாப்பு:
- AI output ஒரு ஆரம்ப screening மட்டுமே; உறுதி செய்யப்பட்ட diagnosis அல்ல.
- confidence குறைந்தால் model uncertain/unknown என பதிலளிக்கலாம்.
- இந்த app pesticide dosage அல்லது மருந்து prescription வழங்காது.
- உண்மையான வயல் படங்களால் சோதனை செய்த பிறகே production accuracy பற்றி
  முடிவு செய்ய வேண்டும்.

குறிப்பு:
Render free plan-ல் memory, sleep, build/runtime வரம்புகள் இருக்கலாம்.
Model startup மற்றும் real-image tests வெற்றியடையாவிட்டால் service-ஐ
production-ready என்று கருத வேண்டாம்.
