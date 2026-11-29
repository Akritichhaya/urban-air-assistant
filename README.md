# Urban Air Quality Assistant

A GenAI-assisted web app that helps families and communities cope with severe winter smog. Enter your city, today's AQI, household and daily routine, and get a ranked plan of **low-emission routines, indoor air quality hacks and sustainable alternatives**, each with a plain explanation of its impact.

## How it works

1. **Rules engine (`app/advisor.py`)** builds the ranked actions and every number (for example, CO2e saved per week by changing commute). Results are deterministic and testable.
2. **Gemini (`app/llm.py`)** rewrites the summary in friendly language for the household. It is given only facts from the rules engine, so it cannot invent statistics.
3. If no API key is set or the call fails, the app falls back to the rules-based summary, so it always works.

## Run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env        # optional: add GEMINI_API_KEY
python run.py               # http://127.0.0.1:5000
pytest                      # run tests
```

## Design choices

- **Security:** strict allow-list validation, 4 KB request cap, per-IP rate limit, CSP and other security headers, API key kept server-side in `.env` (git-ignored), DOM built with `textContent` (no HTML injection), model told to treat inputs as data.
- **Accessibility:** semantic labels, fieldset/legend, skip link, `aria-live` results with focus moved to them, visible focus rings, 44px touch targets, high-contrast colours, reduced-motion respected, no colour-only meaning.
- **Efficiency:** no front-end framework or external assets, one small API call, Gemini output capped at 200 tokens.
- **Testing:** unit tests for the rules and validators, API tests for success, fallback, bad input, headers and rate limiting.

## Limits

AQI is entered by the user (no live data feed). Emission factors are approximate averages. This is general guidance, not medical advice.

## Production notes

- `gunicorn.conf.py` sets a small, memory-friendly worker and thread layout. Start command: `gunicorn "app:create_app()"`.
- `requirements.txt` holds runtime packages only. `requirements-dev.txt` adds pytest and ruff.
- Gemini client is created once, calls time out after 8 s, and identical requests are served from a small in-memory cache.
- The rate limiter has bounded memory and reads the real client IP behind a proxy.
- GitHub Actions (`.github/workflows/ci.yml`) runs ruff and pytest on every push.
