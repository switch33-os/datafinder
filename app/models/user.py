import hashlib
import secrets
import sqlite3
from app.models.db import get_connection


def _hash_password(password: str, salt: bytes) -> str:
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000)
    return dk.hex()


class UserRepository:

    # ── 认证相关 ──
    @staticmethod
    def create_user(username: str, password: str, role_id: int = 1) -> bool:
        salt = secrets.token_bytes(16)
        password_hash = _hash_password(password, salt)
        try:
            with get_connection() as conn:
                conn.execute(
                    "INSERT INTO users (username, password_hash, salt, role_id) VALUES (?, ?, ?, ?)",
                    (username, password_hash, salt.hex(), role_id)
                )
            return True
        except sqlite3.IntegrityError:
            return False

    @staticmethod
    def get_user_by_username(username: str):
        with get_connection() as conn:
            return conn.execute(
                "SELECT u.*, r.name AS role_name FROM users u LEFT JOIN roles r ON u.role_id = r.id WHERE u.username = ?",
                (username,)
            ).fetchone()

    @staticmethod
    def verify_user(username: str, password: str) -> bool:
        row = UserRepository.get_user_by_username(username)
        if not row:
            return False
        salt = bytes.fromhex(row["salt"])
        return _hash_password(password, salt) == row["password_hash"]

    # ── CRUD ──
    @staticmethod
    def get_list(page: int = 1, page_size: int = 20, keyword: str = ""):
        with get_connection() as conn:
            where = ""
            params = []
            if keyword:
                where = "WHERE u.username LIKE ?"
                params.append(f"%{keyword}%")
            offset = (page - 1) * page_size
            total = conn.execute(
                f"SELECT COUNT(*) FROM users u {where}", params
            ).fetchone()[0]
            rows = conn.execute(
                f"SELECT u.id, u.username, u.role_id, u.status, u.create_at, r.name AS role_name "
                f"FROM users u LEFT JOIN roles r ON u.role_id = r.id {where} "
                f"ORDER BY u.id DESC LIMIT ? OFFSET ?",
                params + [page_size, offset]
            ).fetchall()
            return [dict(r) for r in rows], total

    @staticmethod
    def get_by_id(user_id: int):
        with get_connection() as conn:
            return conn.execute(
                "SELECT u.*, r.name AS role_name FROM users u LEFT JOIN roles r ON u.role_id = r.id WHERE u.id = ?",
                (user_id,)
            ).fetchone()

    @staticmethod
    def update_user(user_id: int, username: str = None, password: str = None,
                    role_id: int = None, status: int = None) -> bool:
        with get_connection() as conn:
            sets, params = [], []
            if username is not None:
                sets.append("username = ?"); params.append(username)
            if password is not None:
                salt = secrets.token_bytes(16)
                sets.append("password_hash = ?"); params.append(_hash_password(password, salt))
                sets.append("salt = ?"); params.append(salt.hex())
            if role_id is not None:
                sets.append("role_id = ?"); params.append(role_id)
            if status is not None:
                sets.append("status = ?"); params.append(status)
            if not sets:
                return False
            params.append(user_id)
            conn.execute(f"UPDATE users SET {', '.join(sets)} WHERE id = ?", params)
            return True

    @staticmethod
    def delete_user(user_id: int) -> bool:
        with get_connection() as conn:
            conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
            return True

    @staticmethod
    def toggle_status(user_id: int) -> int:
        """切换启用/禁用，返回新状态"""
        with get_connection() as conn:
            row = conn.execute("SELECT status FROM users WHERE id = ?", (user_id,)).fetchone()
            if not row:
                return -1
            new_status = 0 if row["status"] == 1 else 1
            conn.execute("UPDATE users SET status = ? WHERE id = ?", (new_status, user_id))
            return new_status
