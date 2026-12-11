"""LineLift backend: Flask app factory."""
from flask import Flask, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager

from . import auth as auth_service
from . import calendar_service
from .errors import ApiError


def build_repository(config):
    """THE PLACE TO PLUG IN A REAL DATABASE.
    Write a class that subclasses linelift.repository.Repository, then return an instance here, e.g.
        if config["REPOSITORY"] == "mysql":
            from .mysql_repo import MySQLRepository
            return MySQLRepository(config["DATABASE_URL"])
    """
    kind = config.get("REPOSITORY", "sqlite")
    if kind == "memory":
        from .memory_repo import MemoryRepository
        return MemoryRepository()
    if kind == "sqlite":
        from .sqlite_repo import SQLiteRepository
        return SQLiteRepository(config.get("DATABASE_PATH", "linelift.db"), config.get("TIMEZONE", "Asia/Manila"))
    raise RuntimeError(f"Unknown REPOSITORY {config['REPOSITORY']!r}: add it in build_repository().")


def create_app(overrides=None, repo=None):
    app = Flask(__name__)
    app.config.from_object("config.Config")
    app.config.update(overrides or {})

    repo = repo or build_repository(app.config)
    throttle = auth_service.LoginThrottle(app.config["LOGIN_MAX_FAILURES"], app.config["LOGIN_LOCK_SECONDS"])
    app.extensions["linelift"] = {"repo": repo, "throttle": throttle}
    CORS(app, resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}})

    jwt = JWTManager(app)
    jwt.token_in_blocklist_loader(lambda header, payload: repo.is_token_revoked(payload["jti"]))

    def unauthorized(message):
        return jsonify(error={"code": "unauthorized", "message": message}), 401
    jwt.unauthorized_loader(lambda reason: unauthorized("Please sign in first."))
    jwt.invalid_token_loader(lambda reason: unauthorized("Your session is not valid. Please sign in again."))
    jwt.expired_token_loader(lambda header, payload: unauthorized("Your session expired. Please sign in again."))
    jwt.revoked_token_loader(lambda header, payload: unauthorized("You are signed out. Please sign in again."))

    @app.errorhandler(ApiError)
    def api_error(e):
        body = {"code": e.code, "message": e.message}
        if e.retry_after:
            body["retry_after"] = e.retry_after
        response = jsonify(error=body)
        response.status_code = e.status
        if e.retry_after:
            response.headers["Retry-After"] = str(e.retry_after)
        return response

    for status, code, message in [(404, "not_found", "Nothing here."), (405, "method_not_allowed", "That method is not allowed."),
                                  (413, "too_large", "Request too large."), (500, "server_error", "Something went wrong on our side.")]:
        app.register_error_handler(status, lambda e, s=status, c=code, m=message: (jsonify(error={"code": c, "message": m}), s))

    @app.after_request
    def headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Cache-Control"] = "no-store"
        return response

    if app.config["SEED_DEMO"]:
        auth_service.seed_demo_users(repo)
    calendar_service.seed_closures(repo)

    from .routes import admin, appointments, auth, public, queue
    for module, prefix in ((public, "/api"), (auth, "/api"), (queue, "/api"), (appointments, "/api"),
                           (admin, "/api/admin")):
        app.register_blueprint(module.bp, url_prefix=prefix)
    return app
