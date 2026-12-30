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
   npx expo start --go
   ```

4. Install **Expo Go** from the Play Store and scan the QR code. The phone and the
   computer must be on the same Wi-Fi. If the phone cannot connect, check that Windows
   Firewall allows Python and Node.js on the network type your Wi-Fi uses (public or private).

Without Azure and Anthropic keys, the app shows clearly marked sample feedback.

## Installable build

A development build is Talkmint as its own app, with its icon and Google login. It loads
the code from this computer, so the backend and Expo must be running.

```powershell
cd mobile
npx eas-cli@latest login
npx eas-cli@latest build --platform android --profile development
```

Install the APK from the link at the end, then run `npx expo start --dev-client` and scan
the QR code. Build again only when a native package, the icon or `app.json` changes.

## Google login

The Google button is hidden until this is set up. It never appears in Expo Go, because
Expo Go does not contain Google's native code. It needs an installed build of the app.

1. In [Google Cloud Console](https://console.cloud.google.com), create a project and set up
   the OAuth consent screen (Google Auth Platform) for external users.
2. Create an OAuth client of type **Web application**. Put its client ID in `.env` as
   `GOOGLE_CLIENT_ID` and in `mobile/.env` as `EXPO_PUBLIC_GOOGLE_WEB_CLIENT_ID`.
3. Create an OAuth client of type **Android** with package name `com.talkmint.app` and the
   SHA-1 of the key that signs the build. Add another one for each signing key, including
   the Google Play app signing key.

## Check the code

```powershell
cd backend; .venv\Scripts\ruff check .; .venv\Scripts\python -m pytest --cov=app
cd mobile; npm run type-check; npx expo-doctor
```
