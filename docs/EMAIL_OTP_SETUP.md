# Email OTP on Registration — Setup Guide

When email (SMTP) is configured, a new account must confirm a **6-digit code emailed to them**
before they can sign in. When SMTP is **not** configured, registration stays a single step
(unchanged) — so the app keeps working until you turn this on.

The code uses Python's built-in `smtplib` (no extra package). Any SMTP provider works; **Gmail**
is the easiest for a student project because it can email codes to *any* address for free.

## 1. Create a Gmail App Password

(Use the project's Gmail, e.g. `gunfan1122@gmail.com`.)

1. Turn on **2-Step Verification**: <https://myaccount.google.com/signinoptions/two-step-verification>
   (App Passwords only appear once 2-Step is on.)
2. Go to **App passwords**: <https://myaccount.google.com/apppasswords>
3. Name it "Lost and Found" → **Create** → copy the **16-character** password (looks like
   `abcd efgh ijkl mnop`). Use it **without spaces**: `abcdefghijklmnop`.

> The App Password is a secret. Don't commit it or paste it in chat — set it straight into Vercel.

## 2. Set the SMTP variables on Vercel (backend)

Vercel → your project → **Settings → Environment Variables** → add (Production, and Preview if used):

| Key | Value |
|-----|-------|
| `SMTP_HOST` | `smtp.gmail.com` |
| `SMTP_PORT` | `587` |
| `SMTP_USER` | `gunfan1122@gmail.com` |
| `SMTP_PASSWORD` | your 16-char App Password (no spaces) — mark it **Sensitive** |
| `SMTP_FROM` | `gunfan1122@gmail.com` (optional; defaults to `SMTP_USER`) |
| `SMTP_FROM_NAME` | `Lost & Found` (optional) |

Then **Redeploy** the backend (Deployments → ⋯ → Redeploy, or push a commit).

### Local backend
In `backend/.env`:
```
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=gunfan1122@gmail.com
SMTP_PASSWORD=abcdefghijklmnop
```

## 3. Test

1. Register a new account on the site.
2. You're taken to a **"Verify your email"** screen; the code arrives in your inbox (check spam).
3. Enter the 6-digit code → you're signed in. Trying to log in before verifying is blocked.

## How it works (for the viva)

- A `email_verifications` table stores one row per pending email: the code, a 10-minute expiry, an
  attempt counter (max 5), and a `verified` flag. (It's created automatically on startup.)
- `POST /auth/register` creates the account and, if SMTP is on, emails a code and returns
  `otp_required: true`.
- `POST /auth/verify-otp` checks the code and, on success, marks the email verified and returns a
  login token.
- `POST /auth/resend-otp` sends a fresh code (always returns 204, so it never reveals whether an
  email exists).
- `POST /auth/login` refuses an account whose email is still unverified.
- Accounts created before this feature, and Google sign-ins (already verified by Google), have no
  pending row and are unaffected.

## Troubleshooting

- **535 / auth failed** → wrong App Password, or 2-Step Verification isn't on. Regenerate it.
- **Code never arrives** → check spam; confirm `SMTP_USER` matches the account the App Password
  belongs to; confirm the backend was redeployed after setting the vars.
- **Registration says "couldn't send the verification email"** → the SMTP login/connection failed;
  re-check the four `SMTP_*` values.
- **Gmail limit** → Gmail sends ~500 emails/day, which is plenty for a class.
