from app.models.db import get_connection


class RoleRepository:

    @staticmethod
    def get_list(page: int = 1, page_size: int = 20, keyword: str = ""):
        with get_connection() as conn:
            where, params = "", []
            if keyword:
                where = "WHERE name LIKE ?"
                params.append(f"%{keyword}%")
            total = conn.execute(f"SELECT COUNT(*) FROM roles {where}", params).fetchone()[0]
            offset = (page - 1) * page_size
            rows = conn.execute(
                f"SELECT * FROM roles {where} ORDER BY id ASC LIMIT ? OFFSET ?",
                params + [page_size, offset]
            ).fetchall()
            return [dict(r) for r in rows], total

    @staticmethod
    def get_all():
        with get_connection() as conn:
            return [dict(r) for r in conn.execute("SELECT * FROM roles ORDER BY id ASC").fetchall()]

    @staticmethod
    def get_by_id(role_id: int):
        with get_connection() as conn:
            return conn.execute("SELECT * FROM roles WHERE id = ?", (role_id,)).fetchone()

    @staticmethod
    def create(name: str, description: str = "") -> int:
        with get_connection() as conn:
            cur = conn.execute(
                "INSERT INTO roles (name, description) VALUES (?, ?)",
                (name, description)
            )
            return cur.lastrowid

    @staticmethod
    def update(role_id: int, name: str = None, description: str = None) -> bool:
        sets, params = [], []
        if name is not None:
            sets.append("name = ?"); params.append(name)
        if description is not None:
            sets.append("description = ?"); params.append(description)
        if not sets:
            return False
        params.append(role_id)
        with get_connection() as conn:
            conn.execute(f"UPDATE roles SET {', '.join(sets)} WHERE id = ?", params)
        return True

    @staticmethod
    def delete(role_id: int) -> bool:
        with get_connection() as conn:
            row = conn.execute("SELECT is_system FROM roles WHERE id = ?", (role_id,)).fetchone()
            if not row or row["is_system"] == 1:
                return False
            conn.execute("DELETE FROM roles WHERE id = ?", (role_id,))
            return True

    @staticmethod
    def is_system_role(role_id: int) -> bool:
        with get_connection() as conn:
            row = conn.execute("SELECT is_system FROM roles WHERE id = ?", (role_id,)).fetchone()
            return row and row["is_system"] == 1

    # ── 角色-功能关联 ──
    @staticmethod
    def get_role_functions(role_id: int):
        with get_connection() as conn:
            rows = conn.execute(
                "SELECT function_id FROM role_functions WHERE role_id = ?", (role_id,)
            ).fetchall()
            return [r["function_id"] for r in rows]

    @staticmethod
    def set_role_functions(role_id: int, function_ids: list):
        with get_connection() as conn:
            conn.execute("DELETE FROM role_functions WHERE role_id = ?", (role_id,))
            for fid in function_ids:
                conn.execute(
                    "INSERT OR IGNORE INTO role_functions (role_id, function_id) VALUES (?, ?)",
                    (role_id, fid)
                )
