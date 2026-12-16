
from flask import Blueprint, current_app, jsonify, request
from flask_jwt_extended import get_jwt, jwt_required

from .. import auth as svc
from ..rbac import current_user
from ..errors import ApiError
from ..utils import get_repo
from ..validation import json_body, text

bp = Blueprint("auth", __name__)


@bp.post("/auth/register")
def register():
    user = svc.register_student(
        get_repo(),
        json_body(),
        current_app.config.get("FIELD_KEY"),
    )
    return jsonify(user=svc.user_view(user), token=svc.make_token(user)), 201


@bp.post("/auth/login")
def login():
    data = json_body()
    user = svc.authenticate(get_repo(), current_app.extensions["linelift"]["throttle"],
                            text(data, "username", 1, 40).lower(), text(data, "password", 1, 128, strip=False),
                            request.remote_addr)
    return jsonify(user=svc.user_view(user), token=svc.make_token(user))


@bp.post("/auth/logout")
@jwt_required()
def logout():
    claims = get_jwt()
    get_repo().revoke_token(claims["jti"], claims["exp"])
    return jsonify(message="Signed out.")


@bp.get("/auth/me")
@jwt_required()
def me():
    user = current_user()
    if not user:
        raise ApiError(401, "This account no longer exists.", "unauthorized")
    return jsonify(user=svc.user_view(user))
