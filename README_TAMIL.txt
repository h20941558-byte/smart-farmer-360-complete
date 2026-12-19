SMART FARMER 360 - SINGLE DEPLOY PACKAGE
========================================

இந்த ZIP-ல் Frontend + Backend + Plant.id API integration ஒன்றாக உள்ளது.
Frontend: Tamil/English mobile-first web app.
Backend: FastAPI.
AI: Plant.id API v3 health_assessment.

முக்கியம்:
- API Key ZIP-ல் சேர்க்கப்படவில்லை. பாதுகாப்புக்காக தனியாக Render Environment-ல் சேர்க்க வேண்டும்.
- Plant.id API paid credits / plan அடிப்படையில் இயங்கலாம். Kindwise dashboard-ல் balance பார்க்கவும்.
- 8 பயிர்களையும் UI-ல் தேர்வு செய்யலாம். Plant.id வழங்கும் diagnosis அந்த image/model coverage-ஐப் பொறுத்தது; எல்லா 8 பயிர்களுக்கும் 100% நோய் coverage என்று உத்தரவாதம் இல்லை.
- AI output வழிகாட்டுதலுக்கானது மட்டுமே. தெளிப்பு மருந்து / dosage முடிவுகளை வேளாண்மை நிபுணரிடம் உறுதி செய்யவும்.

RENDER DEPLOY (ஒரே service):
1. ZIP extract செய்யவும்.
2. இந்த folder-இல் உள்ள எல்லா files-ஐ GitHub repository root-க்கு upload/replace செய்யவும்.
3. Render Dashboard > New > Blueprint (render.yaml) அல்லது existing Web Service-க்கு repository connect செய்யவும்.
4. Build command: pip install -r requirements.txt
5. Start command: uvicorn main:app --host 0.0.0.0 --port $PORT
6. Render > Environment-ல்:
   Key: PLANT_ID_API_KEY
   Value: Kindwise dashboard-ல் கிடைக்கும் உண்மையான Plant.id secret API key
7. Save and deploy.

DEPLOY ஆன பிறகு:
- Website: https://YOUR-SERVICE.onrender.com/
- Health check: https://YOUR-SERVICE.onrender.com/api/health
- API docs: https://YOUR-SERVICE.onrender.com/docs

பயன்படுத்துவது:
1. Website திறக்கவும்.
2. Scan > Choose Image.
3. Crop select செய்யவும்.
4. Analyze with AI அழுத்தவும்.
5. Result வரும் வரை காத்திருக்கவும்.

பாதுகாப்பு:
- API key-ஐ index.html அல்லது GitHub code-ல் எழுத வேண்டாம்.
- .env.example என்பது மாதிரி மட்டும்; உண்மையான key இல்லை.
