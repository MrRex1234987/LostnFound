# Google Sign-In — Setup Guide

This adds a **"Continue with Google"** button to Login and Register. When someone signs in with
Google, their email is **already verified by Google**, so no separate verification email is needed.
If the account doesn't exist yet, it's created automatically as a `student`.

The code is already in the project. It stays **off** until you set the two environment variables
below, so nothing breaks before you finish setup.

Your deployment:
- **Frontend (GitHub Pages):** `https://mrrex1234987.github.io`
- **Backend (Vercel):** `https://lostn-found-lovat.vercel.app`

> Note: Google uses **website origins (domains)**, not IP addresses. There is no IP to configure —
> you list the exact `https://…` origins your site runs on.

---

## 1. Create a Google OAuth Client ID

1. Go to <https://console.cloud.google.com/> and create (or pick) a project.
2. **APIs & Services → OAuth consent screen**
   - User type: **External** → Create.
   - App name, your support email, developer email → Save.
   - While testing, add your own Google account under **Test users** (or Publish the app later).
3. **APIs & Services → Credentials → Create credentials → OAuth client ID**
   - Application type: **Web application**.
   - **Authorized JavaScript origins** — add each of these (scheme + host only, no path, no slash):
     ```
     https://mrrex1234987.github.io
     http://localhost:5173
     http://127.0.0.1:5173
     ```
   - **Authorized redirect URIs** — **leave empty**. This project uses the Google Identity Services
     token flow (a popup that returns an ID token), which does **not** use redirect URIs.
   - Create → copy the **Client ID** (looks like `1234567890-abc123.apps.googleusercontent.com`).

The **Client secret is not needed** — we only verify Google's ID token, we never exchange a code.

---

## 2. Backend (Vercel) — set the Client ID

The backend already lists `google-auth` in `requirements.txt`, so Vercel installs it on the next
deploy. You just add the env var:

1. Vercel → your project → **Settings → Environment Variables**.
2. Add: `GOOGLE_CLIENT_ID` = the Client ID from step 1 (Production, and Preview if you use it).
3. **Redeploy** the backend (Deployments → ⋯ → Redeploy, or push a commit).

Verify: open `https://lostn-found-lovat.vercel.app/docs` and confirm **POST /auth/google** is listed.
(With the var unset, that endpoint returns `503` and the button stays hidden — that's the safety off-switch.)

### Local backend
In `backend/.env`:
```
GOOGLE_CLIENT_ID=1234567890-abc123.apps.googleusercontent.com
```
Then `pip install -r requirements.txt` (first time, to pull `google-auth`) and run as usual.

---

## 3. Frontend (GitHub Pages) — set the same Client ID

The button reads `VITE_GOOGLE_CLIENT_ID` **at build time**, so it must be present when you build.
Use the **same** Client ID as the backend.

**If you build locally and push `dist`:** create `frontend/.env.production`:
```
VITE_API_URL=https://lostn-found-lovat.vercel.app
VITE_GOOGLE_CLIENT_ID=1234567890-abc123.apps.googleusercontent.com
```
Then:
```
cd frontend
npm install      # only needed the first time; no new packages are required for Google
npm run build    # bakes the Client ID into dist/
```
Deploy `dist/` the way you already do (e.g. `npm run deploy` / push to the Pages branch).

**If GitHub Pages builds via GitHub Actions:** add `VITE_GOOGLE_CLIENT_ID` (and `VITE_API_URL`) as
a repository **Variable** (Settings → Secrets and variables → Actions → Variables) and pass it to the
build step in the workflow, e.g.:
```yaml
      - run: npm ci
        working-directory: frontend
      - run: npm run build
        working-directory: frontend
        env:
          VITE_API_URL: https://lostn-found-lovat.vercel.app
          VITE_GOOGLE_CLIENT_ID: ${{ vars.VITE_GOOGLE_CLIENT_ID }}
```

### Local frontend
In `frontend/.env` (or `.env.local`):
```
VITE_API_URL=http://127.0.0.1:8000
VITE_GOOGLE_CLIENT_ID=1234567890-abc123.apps.googleusercontent.com
```

---

## 4. Test it

1. Open the site → **Sign in**. You should see **"Continue with Google"** under the password button.
2. Click it, pick your Google account.
3. You land signed in; a new account is created on first use.

---

## Troubleshooting

- **No Google button shows** → `VITE_GOOGLE_CLIENT_ID` was empty when the frontend was built. Set it
  and rebuild (it's baked in at build time, not read at runtime).
- **Button shows but sign-in fails / 503** → `GOOGLE_CLIENT_ID` isn't set on the backend, or the
  backend wasn't redeployed. Check `/docs` has **POST /auth/google** and the var is present.
- **"origin is not allowed" / popup closes instantly** → the site's origin isn't in **Authorized
  JavaScript origins**. It must match exactly, including `https://` and no trailing slash.
- **401 "Could not verify your Google sign-in"** → the frontend and backend are using **different**
  Client IDs. They must be identical.
- **"Access blocked / app not verified"** → add your account under **Test users** on the consent
  screen, or publish the app.

---

## What about email verification for password signups?

Google accounts come pre-verified, so Google users need no email step. The ordinary
**email + password** registration does **not** send a verification email — that would need an email
(SMTP) service such as SendGrid, Mailgun, or Gmail SMTP, which is a separate addition. Tell me if you
want that wired in and I'll add a verification-token flow + email sending.
