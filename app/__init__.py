import logging

from dotenv import load_dotenv
from flask import Flask, Response, jsonify, render_template, request
from werkzeug.middleware.proxy_fix import ProxyFix

from .advisor import build_advice
from .llm import personalise_summary
from .ratelimit import RateLimiter
from .validators import ValidationError, validate_profile

RATE_LIMIT, WINDOW_SECONDS = 20, 60
MAX_BODY_BYTES = 4 * 1024
STATIC_MAX_AGE = 86400
CSP = ("default-src 'self'; style-src 'self'; script-src 'self'; "
       "frame-ancestors 'none'; base-uri 'none'")


def create_app() -> Flask:
    load_dotenv()
    logging.basicConfig(level=logging.INFO)
    app = Flask(__name__)
    # Behind Render's proxy, read the real client IP so limits apply per user.
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1)  # type: ignore[method-assign]
    app.config.update(MAX_CONTENT_LENGTH=MAX_BODY_BYTES,
                      SEND_FILE_MAX_AGE_DEFAULT=STATIC_MAX_AGE)
    app.json.compact = True
    limiter = RateLimiter(RATE_LIMIT, WINDOW_SECONDS)

    @app.after_request
    def add_security_headers(resp: Response) -> Response:
        resp.headers["Content-Security-Policy"] = CSP
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["Referrer-Policy"] = "no-referrer"
        return resp

    @app.get("/")
    def index() -> str:
        return render_template("index.html")

    @app.get("/healthz")
    def healthz() -> Response:
        return jsonify(status="ok")

    @app.post("/api/advice")
    def advice():
        if not limiter.allow(request.remote_addr or "unknown"):
            return jsonify(error="Too many requests. Try again in a minute."), 429
        try:
            profile = validate_profile(request.get_json(silent=True))
        except ValidationError as exc:
            return jsonify(error=str(exc)), 400
        result = build_advice(profile)
        text = personalise_summary(profile, result)
        result["source"] = "gemini" if text else "rules"
        if text:
            result["summary"] = text
        return jsonify(result)

    return app
