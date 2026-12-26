# Production Deployment & Android Mobile Guide (Phase 7)

This guide covers deploying **LAKSHYA (`v1.0`)** safely for real customers (e.g., 100+ users), wrapping the web app as an Android app with **Capacitor**, and wiring **Firebase Cloud Messaging (FCM)** push notifications.

---

## 1. Supabase Production Checklist

Before opening LAKSHYA to real users:

1. Confirm both SQL migrations have been executed:
   - `supabase/migrations/20261225000001_initial_schema.sql`
   - `supabase/migrations/20261226000001_grant_table_privileges.sql`
   - `supabase/seed.sql`
2. Go to **Authentication → Sign In / Providers → Email** and ensure **Confirm email** is **ON**.
3. Go to **Authentication → URL Configuration**:
   - **Site URL:** `https://your-app.vercel.app`
   - **Redirect URLs:** add `https://your-app.vercel.app/reset-password`
4. Verify Row Level Security (RLS) is enabled on all 20 tables in **Table Editor**.

---

## 2. Deploy the Backend (FastAPI on Render / Railway / Cloud Run)

A production-ready [`backend/Dockerfile`](../backend/Dockerfile) is included (runs as a non-root user and listens on `$PORT`).

1. Push the `LAKSHYA` repository to GitHub (confirm `.env` is ignored by `.gitignore`).
2. Create a new **Web Service** on **Render** (or **Railway** / **Fly.io** / **Cloud Run**) with:
   - **Root Directory:** `backend`
   - **Runtime:** Docker (auto-detects `Dockerfile`)
3. Set these **Environment Variables** in your hosting dashboard:
   ```env
   APP_ENV=production
   DEBUG=false
   CORS_ORIGINS=https://your-app.vercel.app
   SUPABASE_URL=https://YOUR-PROJECT-REF.supabase.co
   SUPABASE_ANON_KEY=YOUR_PUBLISHABLE_OR_ANON_KEY
   OPENAI_API_KEY=YOUR_PAID_PRODUCTION_KEY
   OPENAI_BASE_URL=https://api.openai.com/v1
   OPENAI_MODEL=gpt-4o-mini
   AI_DAILY_LIMIT_PER_USER=30
   ```
   - For **100 real customers**, use a **paid API tier** (`gpt-4o-mini` or paid Gemini Flash) with a hard monthly spend limit (e.g., \$10/month) so free-tier rate limits never interrupt users and customer prompts aren't used for training.
4. Verify health at `https://your-backend-url/api/v1/health`.

---

## 3. Deploy the Frontend (React + Vite on Vercel)

[`frontend/vercel.json`](../frontend/vercel.json) configures SPA routing rewrites and HTTP security headers automatically.

1. Go to https://vercel.com → **Add New Project** → import your GitHub repo.
2. Set **Root Directory** to `frontend`.
3. Add **Environment Variables**:
   ```env
   VITE_SUPABASE_URL=https://YOUR-PROJECT-REF.supabase.co
   VITE_SUPABASE_ANON_KEY=YOUR_PUBLISHABLE_OR_ANON_KEY
   VITE_API_BASE_URL=https://your-backend-url/api/v1
   ```
   *(Never add `OPENAI_API_KEY` or `SUPABASE_SERVICE_ROLE_KEY` to Vercel.)*
4. Click **Deploy**.

---

## 4. Android App Packaging (Capacitor)

From `LAKSHYA/frontend` (requires Android Studio installed locally for final APK/AAB compilation):

```powershell
cd frontend
npm.cmd install @capacitor/core @capacitor/cli @capacitor/android @capacitor/push-notifications
npm.cmd run build
npx cap add android
npx cap sync android
npx cap open android
```

[`frontend/capacitor.config.ts`](../frontend/capacitor.config.ts) is already pre-configured with `appId: 'app.lakshya.life'`, `appName: 'LAKSHYA'`, and `webDir: 'dist'`.

---

## 5. Firebase Cloud Messaging (FCM) Push Notifications

1. Create a Firebase project at https://console.firebase.google.com.
2. Register your Android app (`app.lakshya.life`), download **`google-services.json`**, and place it in `frontend/android/app/`.
3. On login inside the Android app, request notification permission via `@capacitor/push-notifications` and send the returned FCM token to the already-live backend endpoint:
   ```http
   POST /api/v1/calendar/device-tokens
   Authorization: Bearer <supabase_access_token>
   Content-Type: application/json

   { "token": "<fcm-device-token>", "platform": "android", "device_name": "Pixel 8" }
   ```
4. Store your Firebase Admin service account JSON strictly on the backend hosting platform to send push notifications from a scheduled worker (e.g., every 5 minutes via cron) for due rows in `public.reminders`.
