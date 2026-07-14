import json
import requests
from app.models.db import get_connection
from app.models.model_engine import ModelEngineRepository


class AgentRepository:

    @staticmethod
    def get_list(page: int = 1, page_size: int = 20, keyword: str = "", agent_type: str = ""):
        with get_connection() as conn:
            where, params = [], []
            if keyword:
                where.append("(a.name LIKE ? OR a.code LIKE ?)")
                params.extend([f"%{keyword}%", f"%{keyword}%"])
            if agent_type:
                where.append("a.agent_type = ?")
                params.append(agent_type)
            w = "WHERE " + " AND ".join(where) if where else ""
            total = conn.execute(f"SELECT COUNT(*) FROM agents a {w}", params).fetchone()[0]
            offset = (page - 1) * page_size
            rows = conn.execute(
                f"SELECT a.*, m.name AS model_name FROM agents a LEFT JOIN model_engines m ON a.model_engine_id = m.id "
                f"{w} ORDER BY a.id DESC LIMIT ? OFFSET ?",
                params + [page_size, offset]
            ).fetchall()
            return [dict(r) for r in rows], total

    @staticmethod
    def get_all_enabled():
        with get_connection() as conn:
            rows = conn.execute("SELECT * FROM agents WHERE status = 1 ORDER BY id").fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def get_by_code(code: str):
        with get_connection() as conn:
            row = conn.execute("SELECT * FROM agents WHERE code = ? AND status = 1", (code,)).fetchone()
            return dict(row) if row else None

    @staticmethod
    def get_by_id(agent_id: int):
        with get_connection() as conn:
            row = conn.execute(
                "SELECT a.*, m.name AS model_name FROM agents a LEFT JOIN model_engines m ON a.model_engine_id = m.id WHERE a.id = ?",
                (agent_id,)
            ).fetchone()
            return dict(row) if row else None

    @staticmethod
    def create(**kwargs) -> int:
        with get_connection() as conn:
            cur = conn.execute(
                """INSERT INTO agents (name, code, agent_type, description, avatar, model_engine_id,
                   system_prompt, skill_config, crawl4ai_config, api_url, api_method, api_headers,
                   api_params_template, response_type, card_template, status)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (kwargs.get("name", ""), kwargs.get("code", ""), kwargs.get("agent_type", "llm"),
                 kwargs.get("description", ""), kwargs.get("avatar", ""), kwargs.get("model_engine_id"),
                 kwargs.get("system_prompt", ""), kwargs.get("skill_config", "{}"),
                 kwargs.get("crawl4ai_config", "{}"), kwargs.get("api_url", ""),
                 kwargs.get("api_method", "GET"), kwargs.get("api_headers", "{}"),
                 kwargs.get("api_params_template", "{}"), kwargs.get("response_type", "json"),
                 kwargs.get("card_template", ""), kwargs.get("status", 1))
            )
            return cur.lastrowid

    @staticmethod
    def update(agent_id: int, **kwargs) -> bool:
        allowed = ["name", "code", "agent_type", "description", "avatar", "model_engine_id",
                   "system_prompt", "skill_config", "crawl4ai_config", "api_url", "api_method",
                   "api_headers", "api_params_template", "response_type", "card_template", "status"]
        sets, params = [], []
        for k in allowed:
            if k in kwargs and kwargs[k] is not None:
                sets.append(f"{k} = ?")
                params.append(kwargs[k])
        if not sets:
            return False
        sets.append("update_at = datetime('now','localtime')")
        params.append(agent_id)
        with get_connection() as conn:
            conn.execute(f"UPDATE agents SET {', '.join(sets)} WHERE id = ?", params)
        return True

    @staticmethod
    def delete(agent_id: int):
        with get_connection() as conn:
            conn.execute("DELETE FROM agents WHERE id = ?", (agent_id,))


class AgentEngine:
    """数字员工执行引擎"""

    @staticmethod
    def execute(agent_code: str, user_input: str, context: dict = None) -> dict:
        """执行数字员工任务，返回结果字典"""
        agent = AgentRepository.get_by_code(agent_code)
        if not agent:
            return {"success": False, "error": f"数字员工 {agent_code} 不存在或已禁用"}

        if agent["agent_type"] == "llm":
            return AgentEngine._execute_llm(agent, user_input, context)
        else:
            return AgentEngine._execute_api(agent, user_input, context)

    @staticmethod
    def _execute_llm(agent: dict, user_input: str, context: dict) -> dict:
        """LLM 型员工执行"""
        engine_id = agent["model_engine_id"]
        if not engine_id:
            # 使用系统默认模型
            default = ModelEngineRepository.get_default()
            if not default:
                return {"success": False, "error": "无可用模型引擎"}
            engine_id = default["id"]

        engine = ModelEngineRepository.get_by_id(engine_id)
        if not engine:
            return {"success": False, "error": "模型引擎不存在"}

        client = ModelEngineRepository.get_client(engine_id)

        messages = [{"role": "system", "content": agent["system_prompt"] or "你是一个有用的助手。"}]

        # 注入技能上下文
        skill_config = {}
        try:
            skill_config = json.loads(agent["skill_config"])
        except (json.JSONDecodeError, TypeError):
            pass

        if skill_config:
            skill_desc = json.dumps(skill_config, ensure_ascii=False)
            messages.append({"role": "system", "content": f"可用技能: {skill_desc}"})

        # 注入 Crawl4ai 上下文
        crawl_config = {}
        try:
            crawl_config = json.loads(agent["crawl4ai_config"])
        except (json.JSONDecodeError, TypeError):
            pass

        if crawl_config:
            # 如果配置了 crawl4ai 且输入是 URL
            crawl_result = AgentEngine._try_crawl(user_input, crawl_config)
            if crawl_result:
                messages.append({"role": "system", "content": f"网页采集结果: {crawl_result}"})

        messages.append({"role": "user", "content": user_input})

        try:
            resp = client.chat.completions.create(
                model=engine["model_id"],
                messages=messages,
                temperature=engine["temperature"],
                max_tokens=engine["max_tokens"],
                stream=False
            )
            content = resp.choices[0].message.content
            tokens = resp.usage.total_tokens if resp.usage else 0
            ModelEngineRepository.add_token_stats(engine_id, tokens)

            return {
                "success": True,
                "type": "text",
                "content": content,
                "agent_name": agent["name"],
                "model_name": engine["name"],
                "tokens": tokens
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    @staticmethod
    def _execute_api(agent: dict, user_input: str, context: dict) -> dict:
        """API 型员工执行"""
        url = agent["api_url"]
        if not url:
            return {"success": False, "error": "API URL 未配置"}

        headers = {}
        try:
            headers = json.loads(agent["api_headers"])
        except (json.JSONDecodeError, TypeError):
            pass

        params_template = {}
        try:
            params_template = json.loads(agent["api_params_template"])
        except (json.JSONDecodeError, TypeError):
            pass

        # 替换模板变量
        params = {}
        for k, v in params_template.items():
            v = str(v).replace("{input}", user_input)
            params[k] = v

        method = agent["api_method"].upper()

        try:
            if method == "GET":
                resp = requests.get(url, headers=headers, params=params, timeout=30)
            else:
                resp = requests.post(url, headers=headers, json=params, timeout=30)

            resp_type = agent["response_type"]
            if resp_type == "card" and agent["card_template"]:
                card_html = agent["card_template"]
                try:
                    data = resp.json()
                    for k, v in data.items():
                        card_html = card_html.replace("{" + k + "}", str(v))
                except (json.JSONDecodeError, ValueError):
                    card_html = card_html.replace("{content}", resp.text)

                return {
                    "success": True,
                    "type": "card",
                    "content": card_html,
                    "raw": resp.text[:500],
                    "agent_name": agent["name"]
                }

            return {
                "success": True,
                "type": "json",
                "content": resp.text[:2000],
                "agent_name": agent["name"]
            }
        except requests.RequestException as e:
            return {"success": False, "error": f"API请求失败: {str(e)}"}

    @staticmethod
    def _try_crawl(user_input: str, crawl_config: dict) -> str:
        """尝试对用户输入中的 URL 进行爬取"""
        import re
        urls = re.findall(r'https?://[^\s]+', user_input)
        if not urls:
            return ""

        target_url = urls[0]
        try:
            headers = crawl_config.get("headers", {})
            if isinstance(headers, str):
                try:
                    headers = json.loads(headers)
                except (json.JSONDecodeError, TypeError):
                    headers = {}

            resp = requests.get(target_url, headers=headers, timeout=15)
            # 简单提取文本
            import re as re2
            text = re2.sub(r'<[^>]+>', ' ', resp.text[:5000])
            text = re2.sub(r'\s+', ' ', text).strip()
            return text[:3000]
        except Exception:
            return ""
