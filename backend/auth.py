"""Session-based authentication and role-based access helpers."""

from functools import wraps
from typing import Any, Callable, Optional
from flask import jsonify, session
from werkzeug.security import check_password_hash, generate_password_hash

from backend.database import get_connection


def hash_password(raw_password: str) -> str:
    """Hash a plaintext password using Werkzeug's secure PBKDF2/scrypt hash."""
    return generate_password_hash(raw_password)


def verify_password(raw_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against its stored hash."""
    return check_password_hash(password_hash, raw_password)


def get_current_user() -> Optional[dict[str, Any]]:
    """Return the logged-in user dict from the active Flask session, or None."""
    user_id = session.get("user_id")
    if not user_id:
        return None
    with get_connection() as conn:
        row = conn.execute(
            "SELECT id, name, email, role, department, year, created_at FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
    return dict(row) if row else None


def login_required(fn: Callable) -> Callable:
    """Decorator protecting endpoints that require an authenticated user."""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = get_current_user()
        if not user:
            return jsonify({"error": "Authentication required. Please sign in first."}), 401
        return fn(*args, **kwargs)
    return wrapper


def admin_required(fn: Callable) -> Callable:
    """Decorator protecting endpoints restricted to administrator accounts."""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = get_current_user()
        if not user:
            return jsonify({"error": "Authentication required. Please sign in as Admin."}), 401
        if user["role"] != "admin":
            return jsonify({"error": "Admin privileges required for this action."}), 403
        return fn(*args, **kwargs)
    return wrapper
