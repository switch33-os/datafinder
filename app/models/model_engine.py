from openai import OpenAI
from app.models.db import get_connection


MODEL_TYPES = ["text", "image", "audio", "video", "multimodal", "embedding"]


class ModelEngineRepository:

    @staticmethod
    def get_list(page: int = 1, page_size: int = 6, keyword: str = "", model_type: str = ""):
        with get_connection() as conn:
            where, params = [], []
            if keyword:
                where.append("(name LIKE ? OR model_id LIKE ?)")
                params.extend([f"%{keyword}%", f"%{keyword}%"])
            if model_type:
                where.append("model_type = ?")
                params.append(model_type)
            where_clause = "WHERE " + " AND ".join(where) if where else ""
            total = conn.execute(
                f"SELECT COUNT(*) FROM model_engines {where_clause}", params
            ).fetchone()[0]
            offset = (page - 1) * page_size
            rows = conn.execute(
                f"SELECT * FROM model_engines {where_clause} ORDER BY is_default DESC, id DESC LIMIT ? OFFSET ?",
                params + [page_size, offset]
            ).fetchall()
            return [dict(r) for r in rows], total

    @staticmethod
    def get_all_enabled():
        with get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM model_engines WHERE status = 1 ORDER BY is_default DESC"
            ).fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def get_default():
        with get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM model_engines WHERE is_default = 1 AND status = 1 LIMIT 1"
            ).fetchone()
            return dict(row) if row else None

    @staticmethod
    def get_by_id(engine_id: int):
        with get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM model_engines WHERE id = ?", (engine_id,)
            ).fetchone()
            return dict(row) if row else None

    @staticmethod
    def create(**kwargs) -> int:
        with get_connection() as conn:
            # 如果设为默认，先取消其他默认
            if kwargs.get("is_default"):
                conn.execute("UPDATE model_engines SET is_default = 0")

            cur = conn.execute(
                """INSERT INTO model_engines (name, model_id, api_base, api_key, model_type,
                   system_prompt, temperature, top_p, max_tokens, context_length, is_default, status)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (kwargs.get("name", ""), kwargs.get("model_id", ""),
                 kwargs.get("api_base", "https://api.openai.com/v1"),
                 kwargs.get("api_key", ""), kwargs.get("model_type", "text"),
                 kwargs.get("system_prompt", "你是一个有帮助的AI助手。"),
                 kwargs.get("temperature", 0.7), kwargs.get("top_p", 1.0),
                 kwargs.get("max_tokens", 2048), kwargs.get("context_length", 4096),
                 kwargs.get("is_default", 0), kwargs.get("status", 1))
            )
            return cur.lastrowid

    @staticmethod
    def update(engine_id: int, **kwargs) -> bool:
        with get_connection() as conn:
            if kwargs.get("is_default"):
                conn.execute("UPDATE model_engines SET is_default = 0")

            allowed = ["name", "model_id", "api_base", "api_key", "model_type",
                       "system_prompt", "temperature", "top_p", "max_tokens",
                       "context_length", "is_default", "status"]
            sets, params = [], []
            for k in allowed:
                if k in kwargs and kwargs[k] is not None:
                    sets.append(f"{k} = ?")
                    params.append(kwargs[k])
            if not sets:
                return False
            params.append(engine_id)
            conn.execute(f"UPDATE model_engines SET {', '.join(sets)} WHERE id = ?", params)
        return True

    @staticmethod
    def delete(engine_id: int):
        with get_connection() as conn:
            conn.execute("DELETE FROM model_engines WHERE id = ?", (engine_id,))

    @staticmethod
    def add_token_stats(engine_id: int, tokens: int):
        with get_connection() as conn:
            conn.execute(
                "UPDATE model_engines SET total_tokens = total_tokens + ?, total_calls = total_calls + 1 WHERE id = ?",
                (tokens, engine_id)
            )

    @staticmethod
    def get_client(engine_id: int) -> OpenAI:
        """获取OpenAI客户端"""
        engine = ModelEngineRepository.get_by_id(engine_id)
        if not engine:
            return None
        return OpenAI(api_key=engine["api_key"], base_url=engine["api_base"])

    @staticmethod
    def chat_stream(engine_id: int, messages: list):
        """SSE流式对话生成器"""
        engine = ModelEngineRepository.get_by_id(engine_id)
        if not engine:
            yield "data: [ERROR] 模型不存在\n\n"
            return

        client = OpenAI(api_key=engine["api_key"], base_url=engine["api_base"])
        try:
            stream = client.chat.completions.create(
                model=engine["model_id"],
                messages=messages,
                temperature=engine["temperature"],
                top_p=engine["top_p"],
                max_tokens=engine["max_tokens"],
                stream=True
            )
            total_tokens = 0
            for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    content = chunk.choices[0].delta.content
                    total_tokens += len(content)
                    yield f"data: {content}\n\n"
            yield f"data: [TOKENS:{total_tokens}]\n\n"
            yield "data: [DONE]\n\n"
            ModelEngineRepository.add_token_stats(engine_id, total_tokens)
        except Exception as e:
            yield f"data: [ERROR] {str(e)}\n\n"
