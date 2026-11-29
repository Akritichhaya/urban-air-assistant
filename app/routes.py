"""HTTP routes."""
from flask import Blueprint, Response, jsonify, render_template, request

from .advisor import build_advice
from .llm import personalise_summary
from .ratelimit import RateLimiter
from .validators import ValidationError, validate_profile


def create_blueprint(limiter: RateLimiter) -> Blueprint:
    """Build the routes, sharing one rate limiter across requests."""
    bp = Blueprint("main", __name__)

    @bp.get("/")
    def index() -> str:
        return render_template("index.html")

    @bp.get("/healthz")
    def healthz() -> Response:
        return jsonify(status="ok")

    @bp.post("/api/advice")
    def advice() -> Response | tuple[Response, int]:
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

    return bp
