"""Urban Air Quality Assistant: application factory."""
import logging

from dotenv import load_dotenv
from flask import Flask, Response
from flask.json.provider import DefaultJSONProvider
from werkzeug.middleware.proxy_fix import ProxyFix

from . import config
from .ratelimit import RateLimiter
from .routes import create_blueprint


def create_app() -> Flask:
    """Create and configure the Flask app."""
    load_dotenv()
    logging.basicConfig(level=logging.INFO)
    app = Flask(__name__)
    # Behind Render's proxy, read the real client IP so limits apply per user.
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1)  # type: ignore[method-assign]
    app.config.update(MAX_CONTENT_LENGTH=config.MAX_BODY_BYTES,
                      SEND_FILE_MAX_AGE_DEFAULT=config.STATIC_MAX_AGE_SECONDS)
    if isinstance(app.json, DefaultJSONProvider):
        app.json.compact = True

    limiter = RateLimiter(config.RATE_LIMIT_REQUESTS, config.RATE_LIMIT_WINDOW_SECONDS)
    app.register_blueprint(create_blueprint(limiter))

    @app.after_request
    def add_security_headers(resp: Response) -> Response:
        resp.headers["Content-Security-Policy"] = config.CONTENT_SECURITY_POLICY
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["Referrer-Policy"] = "no-referrer"
        return resp

    return app
