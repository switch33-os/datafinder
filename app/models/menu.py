from app.models.db import get_connection


class MenuRepository:

    @staticmethod
    def get_all():
        with get_connection() as conn:
            rows = conn.execute(
                "SELECT m.*, f.name AS func_name FROM menus m "
                "LEFT JOIN functions f ON m.function_id = f.id "
                "ORDER BY m.parent_id, m.sort_order"
            ).fetchall()
        return [dict(r) for r in rows]

    @staticmethod
    def get_tree():
        """获取菜单树"""
        all_menus = MenuRepository.get_all()
        tree = []
        lookup = {}
        for m in all_menus:
            m["children"] = []
            lookup[m["id"]] = m
        for m in all_menus:
            if m["parent_id"] and m["parent_id"] in lookup:
                lookup[m["parent_id"]]["children"].append(m)
            elif m["parent_id"] == 0:
                tree.append(m)
        return tree

    @staticmethod
    def sync_from_functions():
        """从 functions 表同步到 menus 表"""
        with get_connection() as conn:
            # 获取所有启用的功能
            funcs = conn.execute(
                "SELECT * FROM functions WHERE status = 1 ORDER BY parent_id, sort_order"
            ).fetchall()

            for f in funcs:
                existing = conn.execute(
                    "SELECT id FROM menus WHERE function_id = ?", (f["id"],)
                ).fetchone()
                if existing:
                    # 更新
                    conn.execute(
                        "UPDATE menus SET name=?, parent_id=?, sort_order=?, icon=?, route=? WHERE id=?",
                        (f["name"], f["parent_id"], f["sort_order"], f["icon"], f["route"], existing["id"])
                    )
                else:
                    # 新增
                    conn.execute(
                        "INSERT INTO menus (name, function_id, parent_id, sort_order, icon, route, visible) "
                        "VALUES (?, ?, ?, ?, ?, ?, ?)",
                        (f["name"], f["id"], f["parent_id"], f["sort_order"], f["icon"], f["route"], 1)
                    )

            # 删除 functions 中已不存在的菜单项
            conn.execute(
                "DELETE FROM menus WHERE function_id NOT IN (SELECT id FROM functions WHERE status = 1)"
            )
            return True

    @staticmethod
    def update_sort(menu_id: int, sort_order: int, parent_id: int = None) -> bool:
        sets, params = ["sort_order = ?"], [sort_order]
        if parent_id is not None:
            sets.append("parent_id = ?")
            params.append(parent_id)
        params.append(menu_id)
        with get_connection() as conn:
            conn.execute(f"UPDATE menus SET {', '.join(sets)} WHERE id = ?", params)
        return True

    @staticmethod
    def update_visible(menu_id: int, visible: int) -> bool:
        with get_connection() as conn:
            conn.execute("UPDATE menus SET visible = ? WHERE id = ?", (visible, menu_id))
        return True
