import os
import sqlite3
from sqlite3 import Row


def project_root():
    return os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir))


DB_PATH = os.path.join(project_root(), "database", "finderos.db")


def get_connection():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    with get_connection() as conn:
        # ── 角色表 ──
        conn.execute("""
            CREATE TABLE IF NOT EXISTS roles(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                description TEXT DEFAULT '',
                is_system INTEGER DEFAULT 0,
                create_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
            )
        """)

        # ── 功能权限表 ──
        conn.execute("""
            CREATE TABLE IF NOT EXISTS functions(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                icon TEXT DEFAULT '',
                route TEXT DEFAULT '',
                parent_id INTEGER DEFAULT 0,
                sort_order INTEGER DEFAULT 0,
                status INTEGER DEFAULT 1,
                create_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
            )
        """)

        # ── 角色-功能关联表 ──
        conn.execute("""
            CREATE TABLE IF NOT EXISTS role_functions(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                role_id INTEGER NOT NULL,
                function_id INTEGER NOT NULL,
                FOREIGN KEY (role_id) REFERENCES roles(id) ON DELETE CASCADE,
                FOREIGN KEY (function_id) REFERENCES functions(id) ON DELETE CASCADE,
                UNIQUE(role_id, function_id)
            )
        """)

        # ── 菜单表 ──
        conn.execute("""
            CREATE TABLE IF NOT EXISTS menus(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                function_id INTEGER,
                parent_id INTEGER DEFAULT 0,
                sort_order INTEGER DEFAULT 0,
                icon TEXT DEFAULT '',
                route TEXT DEFAULT '',
                visible INTEGER DEFAULT 1,
                create_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
            )
        """)

        # ── 用户表（兼容迁移：新增 role_id / status 列） ──
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                salt TEXT NOT NULL,
                role_id INTEGER DEFAULT 0,
                status INTEGER DEFAULT 1,
                create_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
                FOREIGN KEY (role_id) REFERENCES roles(id) ON DELETE SET NULL
            )
        """)

        # 兼容旧表：如果 users 表没有 role_id / status 列则补充
        cols = [r[1] for r in conn.execute("PRAGMA table_info(users)").fetchall()]
        if "role_id" not in cols:
            conn.execute("ALTER TABLE users ADD COLUMN role_id INTEGER DEFAULT 0")
        if "status" not in cols:
            conn.execute("ALTER TABLE users ADD COLUMN status INTEGER DEFAULT 1")

        # ── 初始化默认角色 ──
        existing = conn.execute("SELECT COUNT(*) FROM roles").fetchone()[0]
        if existing == 0:
            conn.execute(
                "INSERT INTO roles (name, description, is_system) VALUES (?, ?, ?)",
                ("普通用户", "只能登录前台-用户侧", 1)
            )
            conn.execute(
                "INSERT INTO roles (name, description, is_system) VALUES (?, ?, ?)",
                ("系统管理员", "只能登录后台-后台管理系统", 1)
            )

        # ── 模型引擎表 ──
        conn.execute("""
            CREATE TABLE IF NOT EXISTS model_engines(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                model_id TEXT NOT NULL,
                api_base TEXT NOT NULL DEFAULT 'https://api.openai.com/v1',
                api_key TEXT DEFAULT '',
                model_type TEXT DEFAULT 'text',
                system_prompt TEXT DEFAULT '你是一个有帮助的AI助手。',
                temperature REAL DEFAULT 0.7,
                top_p REAL DEFAULT 1.0,
                max_tokens INTEGER DEFAULT 2048,
                context_length INTEGER DEFAULT 4096,
                is_default INTEGER DEFAULT 0,
                status INTEGER DEFAULT 1,
                total_tokens INTEGER DEFAULT 0,
                total_calls INTEGER DEFAULT 0,
                create_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
            )
        """)

        # ── 数字员工表 ──
        conn.execute("""
            CREATE TABLE IF NOT EXISTS agents(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                code TEXT NOT NULL UNIQUE,
                agent_type TEXT NOT NULL DEFAULT 'llm',
                description TEXT DEFAULT '',
                avatar TEXT DEFAULT '',
                model_engine_id INTEGER,
                system_prompt TEXT DEFAULT '',
                skill_config TEXT DEFAULT '{}',
                crawl4ai_config TEXT DEFAULT '{}',
                api_url TEXT DEFAULT '',
                api_method TEXT DEFAULT 'GET',
                api_headers TEXT DEFAULT '{}',
                api_params_template TEXT DEFAULT '{}',
                response_type TEXT DEFAULT 'json',
                card_template TEXT DEFAULT '',
                status INTEGER DEFAULT 1,
                create_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
                update_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
                FOREIGN KEY (model_engine_id) REFERENCES model_engines(id) ON DELETE SET NULL
            )
        """)

        # ── 深度采集任务表 ──
        conn.execute("""
            CREATE TABLE IF NOT EXISTS deep_collection_tasks(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_id INTEGER NOT NULL,
                task_type TEXT DEFAULT 'deep',
                status TEXT DEFAULT 'pending',
                progress INTEGER DEFAULT 0,
                steps TEXT DEFAULT '[]',
                logs TEXT DEFAULT '',
                result_data TEXT DEFAULT '',
                agent_code TEXT DEFAULT 'collector',
                agent_result TEXT DEFAULT '',
                error TEXT DEFAULT '',
                create_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
                update_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
                FOREIGN KEY (item_id) REFERENCES warehouse_items(id) ON DELETE CASCADE
            )
        """)

        # ── 数据仓库表 ──
        conn.execute("""
            CREATE TABLE IF NOT EXISTS warehouse_items(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                summary TEXT DEFAULT '',
                source_name TEXT DEFAULT '',
                source_url TEXT DEFAULT '',
                raw_url TEXT DEFAULT '',
                deep_collected INTEGER DEFAULT 0,
                deep_data TEXT DEFAULT '',
                create_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
                update_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
                UNIQUE(source_url, title)
            )
        """)

        # ── 瞭望源表 ──
        conn.execute("""
            CREATE TABLE IF NOT EXISTS watch_sources(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                url_template TEXT NOT NULL,
                method TEXT DEFAULT 'GET',
                headers TEXT DEFAULT '{}',
                status INTEGER DEFAULT 1,
                description TEXT DEFAULT '',
                create_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
            )
        """)

        # ── 初始化默认瞭望源：百度新闻 ──
        import json
        baidu_exists = conn.execute(
            "SELECT id FROM watch_sources WHERE name = ?", ("百度新闻",)
        ).fetchone()
        if not baidu_exists:
            default_headers = json.dumps({
                "Accept": "text/html,application/avif,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
                "Accept-Encoding": "gzip, deflate, br, zstd",
                "Accept-Language": "zh-CN,zh;q=0.9",
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "Host": "www.baidu.com",
                "Pragma": "no-cache",
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            }, ensure_ascii=False)
            conn.execute(
                "INSERT INTO watch_sources (name, url_template, method, headers, status, description) VALUES (?, ?, ?, ?, ?, ?)",
                ("百度新闻", "https://www.baidu.com/s?rtt=1&bsst=1&cl=2&tns=news&rsv_dl=ns_pc&word={keyword}&pn={pn}",
                 "GET", default_headers, 1, "百度新闻搜索，{keyword}=关键词，{pn}=分页步长(0/10/20...)")
            )

        # ── 初始化默认采集专员 ──
        collector_exists = conn.execute(
            "SELECT id FROM agents WHERE code = ?", ("collector",)
        ).fetchone()
        if not collector_exists:
            collector_prompt = (
                "你是一名专业的数据采集与分析专员（采集专员）。你的职责是：\n"
                "1. 对用户提供的网页内容进行深度分析和提取\n"
                "2. 提取关键信息：关键词、实体（人名/地名/机构）、分类、情感倾向\n"
                "3. 生成简洁的中文摘要（200字以内）\n"
                "4. 输出结构化的JSON格式结果\n"
                "请确保分析结果准确、全面、有条理。"
            )
            conn.execute(
                """INSERT INTO agents (name, code, agent_type, description, system_prompt,
                   skill_config, crawl4ai_config, status)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                ("采集专员", "collector", "llm", "深度采集专用数字员工，负责网页内容抓取与AI智能分析",
                 collector_prompt,
                 json.dumps({"skills": ["web-scraping", "data-extraction", "nlp-analysis"]}, ensure_ascii=False),
                 json.dumps({"enabled": True, "headers": {"User-Agent": "Mozilla/5.0"}}, ensure_ascii=False),
                 1)
            )

        # -- 初始化成都天气 --
        weather_exists = conn.execute(
            "SELECT id FROM agents WHERE code = ?", ("weather",)
        ).fetchone()
        if not weather_exists:
            conn.execute(
                """INSERT INTO agents (name, code, agent_type, description, system_prompt,
                   skill_config, crawl4ai_config, status)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                ("成都天气", "weather", "llm", "成都及四川地区天气查询助手",
                 "你是成都天气助手，专门回答成都及四川地区的天气、气候相关问题。"
                 "你可以根据你的知识为用户提供：成都当前季节的典型天气情况、各季节气候特点和建议、"
                 "天气相关的生活建议（穿衣、出行等）、空气质量信息。"
                 "请用亲切有用的语气回答，适当加入成都本地特色。",
                 json.dumps({"skills": ["weather", "climate"]}, ensure_ascii=False),
                 json.dumps({"enabled": False}, ensure_ascii=False),
                 1)
            )

        # -- 初始化川哥（文案助手） --
        chuange_exists = conn.execute(
            "SELECT id FROM agents WHERE code = ?", ("chuange",)
        ).fetchone()
        if not chuange_exists:
            conn.execute(
                """INSERT INTO agents (name, code, agent_type, description, system_prompt,
                   skill_config, crawl4ai_config, status)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                ("川哥", "chuange", "llm", "你的专属文案助手，擅长广告/社媒/公文/创意文案",
                 "你是川哥，一位资深文案写作专家。你擅长：广告文案（品牌口号、产品描述）、"
                 "社交媒体文案（朋友圈、小红书、微博、抖音脚本）、公文写作（政府报告、通知公告、工作总结）、"
                 "创意写作（故事、剧本、演讲稿）、商业文案（商业计划书摘要、简历优化、邮件撰写）。"
                 "风格特点：专业但不死板，简洁但有力度，能根据不同场景切换语气。"
                 "每次提供2-3个版本供选择，适当用四川话特色词汇点缀。",
                 json.dumps({"skills": ["copywriting", "creative-writing", "social-media"]}, ensure_ascii=False),
                 json.dumps({"enabled": False}, ensure_ascii=False),
                 1)
            )

        import hashlib
        import secrets
        admin_exists = conn.execute(
            "SELECT id FROM users WHERE username = ?", ("admin",)
        ).fetchone()
        if not admin_exists:
            salt = secrets.token_bytes(16)
            password_hash = hashlib.pbkdf2_hmac(
                "sha256", "admin123".encode("utf-8"), salt, 100_000
            ).hex()
            admin_role = conn.execute(
                "SELECT id FROM roles WHERE name = ?", ("系统管理员",)
            ).fetchone()
            conn.execute(
                "INSERT INTO users (username, password_hash, salt, role_id, status) VALUES (?, ?, ?, ?, ?)",
                ("admin", password_hash, salt.hex(), admin_role["id"] if admin_role else 1, 1)
            )

        conn.commit()
