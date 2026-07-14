from app.models.db import get_connection


class WarehouseRepository:

    @staticmethod
    def get_list(page: int = 1, page_size: int = 20, keyword: str = ""):
        with get_connection() as conn:
            where, params = "", []
            if keyword:
                where = "WHERE title LIKE ? OR summary LIKE ?"
                params.extend([f"%{keyword}%", f"%{keyword}%"])
            total = conn.execute(
                f"SELECT COUNT(*) FROM warehouse_items {where}", params
            ).fetchone()[0]
            offset = (page - 1) * page_size
            rows = conn.execute(
                f"SELECT * FROM warehouse_items {where} ORDER BY id DESC LIMIT ? OFFSET ?",
                params + [page_size, offset]
            ).fetchall()
            return [dict(r) for r in rows], total

    @staticmethod
    def save_items(items: list) -> int:
        """批量保存，相同 source_url+title 则更新，否则新增。返回新增数"""
        saved = 0
        with get_connection() as conn:
            for item in items:
                title = item.get("title", "")
                source_url = item.get("url", "")
                if not title:
                    continue
                existing = conn.execute(
                    "SELECT id FROM warehouse_items WHERE source_url = ? AND title = ?",
                    (source_url, title)
                ).fetchone()
                if existing:
                    conn.execute(
                        "UPDATE warehouse_items SET summary=?, source_name=?, update_at=datetime('now','localtime') WHERE id=?",
                        (item.get("summary", ""), item.get("source_name", ""), existing["id"])
                    )
                else:
                    conn.execute(
                        "INSERT INTO warehouse_items (title, summary, source_name, source_url) VALUES (?, ?, ?, ?)",
                        (title, item.get("summary", ""), item.get("source_name", ""), source_url)
                    )
                    saved += 1
        return saved

    @staticmethod
    def delete(item_id: int):
        with get_connection() as conn:
            conn.execute("DELETE FROM warehouse_items WHERE id = ?", (item_id,))

    @staticmethod
    def mark_deep_collected(item_id: int):
        with get_connection() as conn:
            conn.execute(
                "UPDATE warehouse_items SET deep_collected = 1 WHERE id = ?", (item_id,)
            )

    @staticmethod
    def save_deep_data(item_id: int, deep_data: str):
        with get_connection() as conn:
            conn.execute(
                "UPDATE warehouse_items SET deep_data = ?, deep_collected = 1 WHERE id = ?",
                (deep_data, item_id)
            )
