"""Administrator authentication and route protection helpers."""

from __future__ import annotations

from functools import wraps
from typing import Callable

from flask import jsonify, redirect, request, session, url_for
from werkzeug.security import check_password_hash

from sgms.database import get_db


def authenticate_admin(username: str, password: str) -> dict | None:
    """Verify administrator credentials and return safe user dict if valid."""
    if not username or not password:
        return None
    db = get_db()
    row = db.execute(
        "SELECT id, username, password_hash, full_name, role FROM admins WHERE username = ?",
        (username.strip(),),
    ).fetchone()
    if row is None:
        return None
    if not check_password_hash(row["password_hash"], password):
        return None
    return {
        "id": row["id"],
        "username": row["username"],
        "full_name": row["full_name"],
        "role": row["role"],
    }


def current_admin() -> dict | None:
    """Return the currently logged-in administrator from the session."""
    admin_id = session.get("admin_id")
    if not admin_id:
        return None
    return {
        "id": admin_id,
        "username": session.get("admin_username", "admin"),
        "full_name": session.get("admin_full_name", "Administrator"),
        "role": session.get("admin_role", "Administrator"),
    }


def login_required(view_func: Callable) -> Callable:
    """Decorator protecting HTML routes; redirects unauthenticated visitors to login."""
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if not session.get("admin_id"):
            return redirect(url_for("web.login", next=request.path))
        return view_func(*args, **kwargs)
    return wrapped


def api_login_required(view_func: Callable) -> Callable:
    """Decorator protecting JSON API routes; returns 401 when unauthenticated."""
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if not session.get("admin_id"):
            return jsonify({"error": "Authentication required. Please sign in."}), 401
        return view_func(*args, **kwargs)
    return wrapped
