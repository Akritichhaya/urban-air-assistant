import time
from collections import defaultdict, deque

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request

from .advisor import build_advice
from .llm import personalise_summary
from .validators import ValidationError, validate_profile

RATE_LIMIT, WINDOW_SECONDS = 20, 60


def create_app() -> Flask:
    load_dotenv()
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 4 * 1024  # tiny payloads only
    hits = defaultdict(deque)

    def rate_limited(ip: str) -> bool:
        now, q = time.monotonic(), hits[ip]
        while q and now - q[0] > WINDOW_SECONDS:
            q.popleft()
        if len(q) >= RATE_LIMIT:
            return True
        q.append(now)
        return False

    @app.after_request
    def security_headers(resp):
        resp.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self'; script-src 'self'; "
            "frame-ancestors 'none'; base-uri 'none'")
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["Referrer-Policy"] = "no-referrer"
        return resp

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/healthz")
    def healthz():
        return jsonify(status="ok")

    @app.post("/api/advice")
    def advice():
        if rate_limited(request.remote_addr or "unknown"):
            return jsonify(error="Too many requests. Try again in a minute."), 429
        data = request.get_json(silent=True)
        try:
            profile = validate_profile(data)
        except ValidationError as exc:
            return jsonify(error=str(exc)), 400
        result = build_advice(profile)
        text = personalise_summary(profile, result)
        result["source"] = "gemini" if text else "rules"
        if text:
            result["summary"] = text
        return jsonify(result)

    return app
