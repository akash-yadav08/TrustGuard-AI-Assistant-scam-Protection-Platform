# TrustGuard

AI-assisted scam protection: check suspicious **messages**, **links** and **screenshots**, get an explainable risk estimate, and report scam numbers/links/emails/accounts to a moderated community list.

> TrustGuard gives risk *estimates*, not verdicts. Pattern-based results are labelled "heuristic". Only a match in a threat-intelligence database is labelled "confirmed". A low score never means "safe".

## What is implemented

| Area | Status |
|---|---|
| Auth: register, login, refresh (rotating, single-use), logout, forgot/reset password, roles | Done |
| Message analyzer (17 transparent scam-pattern rules, negation-aware, link extraction) | Done |
| URL scanner (static analysis, brand look-alikes, punycode, IP hosts, shorteners; never visits the URL) | Done |
| Threat intelligence | **Google Safe Browsing** (needs `SAFE_BROWSING_API_KEY`; otherwise reported as "not checked") |
| Screenshot analyzer (Tesseract OCR + QR-code decoding, validated and size-limited, processed in memory) | Done |
| Risk engine (0-100, 4 categories, confidence, uncertainty note, recommendations) | Done |
| LLM explanations | Optional: set `ANTHROPIC_API_KEY`. Without it, rule-based explanations are used and nothing is faked |
| Dashboard, history, pagination | Done |
| Community reports (duplicate detection, per-user votes, masking, moderator verify/reject) | Done |
| Rate limiting (Redis, in-memory fallback), security headers, CORS, Argon2id | Done |
| Docker, Compose, Nginx, GitHub Actions CI + AWS deploy workflow, Prometheus + Grafana | Done |

### Not implemented (be aware)
- **No trained ML model.** The brief mentions scikit-learn/transformers. Shipping a model without a labelled dataset would be fake detection, so detection is rule-based plus optional LLM explanation. The `app/ai` package is where a trained classifier would plug in.
- Only one threat-intel provider (Safe Browsing). Add others (e.g. PhishTank, VirusTotal) in `app/services/threat_intel.py`.
- English-only UI/OCR for now (`TESSERACT_LANG` is configurable).
- Database tables are created with `create_all`. Add Alembic migrations before your first schema change in production.
- The AWS deployment workflow and Docker images were written but **not executed** here (no Docker daemon or AWS account was available while building). The backend test suite and frontend build were run.

## Quick start (Docker)

```bash
cp .env.example .env
# edit .env: set JWT_SECRET, POSTGRES_PASSWORD (and GRAFANA_ADMIN_PASSWORD for monitoring)
python3 -c "import secrets; print(secrets.token_urlsafe(48))"   # use for JWT_SECRET

docker compose up --build
# app: http://localhost:8080
```

Optional monitoring: `docker compose --profile monitoring up -d` then Grafana at http://localhost:3000, Prometheus at http://localhost:9090 (both bound to localhost only).

Create a moderator/admin (to verify community reports):

```bash
docker compose exec backend python -m app.scripts.create_admin you@example.com --role admin
```

## Local development (no Docker)

Backend (Python 3.12+, Tesseract installed for screenshots: `sudo apt install tesseract-ocr`):

```bash
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # SQLite + in-memory cache, fine for development
uvicorn app.main:app --reload   # API docs: http://localhost:8000/docs
pytest -q                       # expected: all tests pass
```

Frontend (Node 22):

```bash
cd frontend
npm install
npm run dev        # http://localhost:5173 (proxies /api to :8000)
npm run build      # type-check + production build
```

## Architecture

```
Browser (React SPA)
   |  HTTPS
Nginx (serves SPA, proxies /api, security headers, hides /metrics)
   |
FastAPI modular monolith
   routes/      thin HTTP layer (validation, status codes)
   services/    business logic: auth, message_analysis, url_analysis, ocr,
                risk (scoring), threat_intel, reports, notification, storage
   ai/          signals, message_heuristics, url_heuristics, explainer (LLM)
   security/    argon2, JWT, RBAC dependencies
   middleware/  rate limiting
   |            |              |
PostgreSQL    Redis        S3 (optional, private)
              (cache, rate limits, refresh-token denylist)
```

### Data flow: analysing a message
1. `POST /api/analyze/message` (JWT required, rate limited, text 5-10,000 chars).
2. `message_heuristics` returns `Signal`s (id, label, weight, evidence snippet).
3. URLs found in the text are parsed and statically analysed; each is sent to Safe Browsing (only the URL string is sent, never fetched).
4. `risk.build_result` combines signals with noisy-OR (`1 - prod(1 - w)`), caps heuristic-only scores at 90, and raises to >= 98 only for a *confirmed* threat-intel match.
5. Confidence and an uncertainty note are computed; recommendations are derived from the signals.
6. Optionally an LLM writes a plain-language explanation of the signals (it never sets the score, and the message is passed as untrusted data).
7. A short preview + the structured result are stored (not the full message).

### Screenshots
Bytes are validated by actually decoding them (Content-Type is not trusted), limited to 5 MB / 25 MP, OCR'd and scanned for QR codes in memory, then passed through the same message pipeline. Storage in S3 is off unless `STORE_UPLOADS=true`.

## API summary

| Method | Path | Notes |
|---|---|---|
| POST | `/api/auth/register`, `/login`, `/refresh`, `/logout` | 201 / 200 / 200 / 204 |
| GET | `/api/auth/me` | current user |
| POST | `/api/auth/forgot-password`, `/reset-password` | same response whether or not the account exists |
| POST | `/api/analyze/message`, `/url`, `/screenshot` | 201, returns full result |
| GET | `/api/analyze/history`, `/url/history`, `/{id}` | paginated (`page`, `page_size`) |
| GET | `/api/dashboard/stats` | totals, distribution, recent, tips |
| POST/GET | `/api/reports` | duplicates return 200 and add a vote |
| PATCH | `/api/reports/{id}/status` | moderator/admin only |
| GET | `/health`, `/metrics` | `/metrics` is blocked at Nginx |

## Security notes
- No secrets in code; the app refuses to start without `DATABASE_URL` and a 32+ char `JWT_SECRET`.
- Argon2id hashing; constant-ish-time login; identical errors for unknown user / wrong password.
- Refresh tokens rotate and are denied after use (Redis denylist; run Redis in production so this works across workers).
- Reset tokens are single-use (bound to the current password hash) and expire in 30 minutes.
- Frontend keeps the access token in memory and the refresh token in `sessionStorage`. For stricter XSS protection move the refresh token to an HttpOnly cookie.
- `TRUST_PROXY=true` must only be set behind a proxy you control (Nginx overwrites `X-Forwarded-For`).
- A strict Content-Security-Policy is set in `frontend/nginx.conf`.

## Colours
The UI palette is taken from your reference screenshot: warm off-white paper (`#FAF9F6`), black ink (`#111`), pastel lavender `#B9A9F3`, periwinkle `#A9BBF9`, cyan `#7FE3F4`, mint `#93E6CF`, pale blue `#D8E7FB` and one orange `#F7A64A` (the "sent back" tag). These are my eyeballed approximations of the screenshot, not sampled values; adjust them in `frontend/tailwind.config.js`. Dark mode inverts paper/ink and keeps the pastel accents. The monospace display font (Space Mono) approximates the screenshot's pixel-style heading font.

## Common problems
| Symptom | Fix |
|---|---|
| App exits: `JWT_SECRET ... at least 32 characters` | Set a longer secret in `.env` |
| `docker compose` says `Set POSTGRES_PASSWORD` | Fill the required values in `.env` |
| Screenshot returns 503 "OCR engine not installed" | Install Tesseract (`apt install tesseract-ocr`); the Docker image already has it |
| All requests return 429 | Rate limit hit; wait a minute or raise `RATE_LIMIT_PER_MINUTE` |
| Threat-intel shows "Not checked" | No `SAFE_BROWSING_API_KEY` set. This is intentional, never a silent pass |
| No password-reset email | SMTP not configured. In development the link is printed in the backend log |
| Frontend cannot reach API in dev | Run the backend on :8000, or set `VITE_PROXY_TARGET` |

See `docs/AWS_DEPLOYMENT.md` for deployment.
