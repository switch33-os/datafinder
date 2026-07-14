from app.models.db import get_connection


class FunctionRepository:

    @staticmethod
    def get_all():
        """获取所有功能（树形结构）"""
        with get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM functions WHERE status = 1 ORDER BY parent_id, sort_order"
            ).fetchall()
        return [dict(r) for r in rows]

    @staticmethod
    def get_all_flat():
        """获取所有功能（含禁用）"""
        with get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM functions ORDER BY parent_id, sort_order"
            ).fetchall()
        return [dict(r) for r in rows]

    @staticmethod
    def get_tree():
        """获取功能树（父节点 + children）"""
        all_funcs = FunctionRepository.get_all()
        tree = []
        lookup = {}
        for f in all_funcs:
            f["children"] = []
            f["checked"] = False
            lookup[f["id"]] = f
        for f in all_funcs:
            if f["parent_id"] and f["parent_id"] in lookup:
                lookup[f["parent_id"]]["children"].append(f)
            else:
                tree.append(f)
        return tree

    @staticmethod
    def get_list(page: int = 1, page_size: int = 20, keyword: str = ""):
        with get_connection() as conn:
            where, params = "", []
            if keyword:
                where = "WHERE name LIKE ?"
                params.append(f"%{keyword}%")
            total = conn.execute(f"SELECT COUNT(*) FROM functions {where}", params).fetchone()[0]
            offset = (page - 1) * page_size
            rows = conn.execute(
                f"SELECT f.*, COALESCE(p.name, '-') AS parent_name "
                f"FROM functions f LEFT JOIN functions p ON f.parent_id = p.id "
                f"{where} ORDER BY f.parent_id, f.sort_order LIMIT ? OFFSET ?",
                params + [page_size, offset]
            ).fetchall()
            return [dict(r) for r in rows], total

    @staticmethod
    def get_parent_options():
        """获取可作为父级的功能（一级功能）"""
        with get_connection() as conn:
            rows = conn.execute(
                "SELECT id, name FROM functions WHERE parent_id = 0 AND status = 1 ORDER BY sort_order"
            ).fetchall()
        return [dict(r) for r in rows]

    @staticmethod
    def create(name: str, icon: str = "", route: str = "", parent_id: int = 0,
               sort_order: int = 0, status: int = 1) -> int:
        with get_connection() as conn:
            cur = conn.execute(
                "INSERT INTO functions (name, icon, route, parent_id, sort_order, status) VALUES (?, ?, ?, ?, ?, ?)",
                (name, icon, route, parent_id, sort_order, status)
            )
            return cur.lastrowid

    @staticmethod
    def update(func_id: int, **kwargs) -> bool:
        allowed = ["name", "icon", "route", "parent_id", "sort_order", "status"]
        sets, params = [], []
        for k in allowed:
            if k in kwargs and kwargs[k] is not None:
                sets.append(f"{k} = ?")
                params.append(kwargs[k])
        if not sets:
            return False
        params.append(func_id)
        with get_connection() as conn:
            conn.execute(f"UPDATE functions SET {', '.join(sets)} WHERE id = ?", params)
        return True

    @staticmethod
    def delete(func_id: int) -> bool:
        with get_connection() as conn:
            children = conn.execute(
                "SELECT COUNT(*) FROM functions WHERE parent_id = ?", (func_id,)
            ).fetchone()[0]
            if children > 0:
                return False  # 有子功能不能删
            conn.execute("DELETE FROM functions WHERE id = ?", (func_id,))
            conn.execute("DELETE FROM role_functions WHERE function_id = ?", (func_id,))
            return True

    @staticmethod
    def toggle_status(func_id: int) -> int:
        with get_connection() as conn:
            row = conn.execute("SELECT status FROM functions WHERE id = ?", (func_id,)).fetchone()
            if not row:
                return -1
            new_status = 0 if row["status"] == 1 else 1
            conn.execute("UPDATE functions SET status = ? WHERE id = ?", (new_status, func_id))
            return new_status
