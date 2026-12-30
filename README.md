# Talkmint AI

An Android app for practising spoken English. Speak for up to 60 seconds and get
scores, corrections and the words to practise.

- `backend/`: FastAPI and PostgreSQL
- `mobile/`: React Native with Expo
- `INITIAL.md`: product plan

## Run it locally (Windows, PowerShell)

You need Docker Desktop, Python 3.12 and Node.js.

1. Copy `.env.example` to `.env` and set `DB_PASSWORD`, `DATABASE_URL` and `SECRET_KEY`.
2. Start the database and backend:

   ```powershell
   docker compose up -d db
   cd backend
   python -m venv .venv
   .venv\Scripts\python -m pip install -r requirements-dev.txt
   .venv\Scripts\alembic upgrade head
   .venv\Scripts\uvicorn app.main:app --host 0.0.0.0 --port 8010
   ```

3. In a second terminal, start the app:

   ```powershell
   cd mobile
   npm install
   npx expo start
   ```

4. Install **Expo Go** from the Play Store and scan the QR code. The phone and the
   computer must be on the same Wi-Fi. If the phone cannot connect, check that Windows
   Firewall allows Python and Node.js on the network type your Wi-Fi uses (public or private).

Without Azure and Anthropic keys, the app shows clearly marked sample feedback.

## Check the code

```powershell
cd backend; .venv\Scripts\ruff check .; .venv\Scripts\python -m pytest --cov=app
cd mobile; npm run type-check; npx expo-doctor
```
