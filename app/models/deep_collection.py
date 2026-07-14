import json
from app.models.db import get_connection
from app.models.warehouse import WarehouseRepository
from app.models.agent import AgentRepository, AgentEngine


class DeepCollectionRepository:

    @staticmethod
    def create_task(item_id: int, task_type: str = "deep", agent_code: str = "collector") -> int:
        """创建深度采集任务"""
        with get_connection() as conn:
            cur = conn.execute(
                """INSERT INTO deep_collection_tasks (item_id, task_type, status, progress, steps, agent_code)
                   VALUES (?, ?, 'pending', 0, '[]', ?)""",
                (item_id, task_type, agent_code)
            )
            return cur.lastrowid

    @staticmethod
    def get_task(task_id: int):
        with get_connection() as conn:
            row = conn.execute(
                """SELECT t.*, w.title AS item_title, w.summary AS item_summary,
                          w.source_url, w.raw_url, w.source_name
                   FROM deep_collection_tasks t
                   LEFT JOIN warehouse_items w ON t.item_id = w.id
                   WHERE t.id = ?""",
                (task_id,)
            ).fetchone()
            return dict(row) if row else None

    @staticmethod
    def get_tasks_by_item(item_id: int, limit: int = 5):
        with get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM deep_collection_tasks WHERE item_id = ? ORDER BY id DESC LIMIT ?",
                (item_id, limit)
            ).fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def update_task(task_id: int, **kwargs):
        allowed = ["status", "progress", "steps", "logs", "result_data",
                   "agent_code", "agent_result", "error"]
        sets, params = [], []
        for k in allowed:
            if k in kwargs and kwargs[k] is not None:
                sets.append(f"{k} = ?")
                params.append(kwargs[k])
        if not sets:
            return
        sets.append("update_at = datetime('now','localtime')")
        params.append(task_id)
        with get_connection() as conn:
            conn.execute(
                f"UPDATE deep_collection_tasks SET {', '.join(sets)} WHERE id = ?",
                params
            )

    @staticmethod
    def append_log(task_id: int, message: str):
        """追加执行日志"""
        task = DeepCollectionRepository.get_task(task_id)
        if not task:
            return
        logs = task.get("logs", "")
        new_logs = (logs + "\n" + message).strip()
        DeepCollectionRepository.update_task(task_id, logs=new_logs)

    @staticmethod
    def update_step(task_id: int, step_index: int, step_data: dict):
        """更新指定步骤的状态"""
        task = DeepCollectionRepository.get_task(task_id)
        if not task:
            return
        steps = []
        try:
            steps = json.loads(task["steps"])
        except (json.JSONDecodeError, TypeError):
            steps = []
        while len(steps) <= step_index:
            steps.append({"name": "", "status": "pending", "progress": 0})
        for k, v in step_data.items():
            steps[step_index][k] = v
        DeepCollectionRepository.update_task(task_id, steps=json.dumps(steps, ensure_ascii=False))

    @staticmethod
    def get_latest_task_by_item(item_id: int):
        """获取某个数据项的最新深度采集任务"""
        with get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM deep_collection_tasks WHERE item_id = ? ORDER BY id DESC LIMIT 1",
                (item_id,)
            ).fetchone()
            return dict(row) if row else None


class DeepCollectionEngine:
    """深度采集引擎 — 调度采集专员 Agent 执行深度采集"""

    # 深度采集的标准执行步骤
    STEPS = [
        {"name": "初始化采集任务", "desc": "准备采集参数和环境"},
        {"name": "获取数据源URL", "desc": "从数据仓库获取待采集的源链接"},
        {"name": "调度采集专员", "desc": "分配采集专员数字员工"},
        {"name": "执行网页抓取", "desc": "采集专员抓取目标网页内容"},
        {"name": "AI智能解析", "desc": "使用LLM解析和结构化采集内容"},
        {"name": "保存采集结果", "desc": "将深度采集结果持久化到数据库"},
    ]

    @staticmethod
    def execute_deep_collect(item_id: int, task_type: str = "deep",
                             agent_code: str = "collector") -> dict:
        """执行一个数据项的深度采集（同步执行）"""
        # 1. 创建任务
        task_id = DeepCollectionRepository.create_task(item_id, task_type, agent_code)

        def update_st(status, progress, step_idx, step_status, msg):
            DeepCollectionRepository.update_task(task_id, status=status, progress=progress)
            DeepCollectionRepository.update_step(task_id, step_idx, step_status)
            DeepCollectionRepository.append_log(task_id, msg)

        try:
            # 步骤1: 初始化
            update_st("running", 5, 0, {"name": "初始化采集任务", "status": "running", "progress": 100},
                       "[初始化] 采集任务已创建，任务ID: " + str(task_id))

            # 步骤2: 获取数据源信息
            update_st("running", 15, 1, {"name": "获取数据源URL", "status": "running", "progress": 50},
                       "[数据源] 正在获取仓库数据...")
            item = None
            with get_connection() as conn:
                row = conn.execute(
                    "SELECT * FROM warehouse_items WHERE id = ?", (item_id,)
                ).fetchone()
                if row:
                    item = dict(row)
            if not item:
                raise ValueError(f"数据项 {item_id} 不存在")

            source_url = item.get("source_url") or item.get("raw_url", "")
            title = item.get("title", "")
            summary = item.get("summary", "")

            update_st("running", 25, 1, {"name": "获取数据源URL", "status": "completed", "progress": 100},
                       f"[数据源] 标题: {title}, URL: {source_url}")

            # 步骤3: 调度采集专员
            update_st("running", 35, 2, {"name": "调度采集专员", "status": "running", "progress": 50},
                       f"[调度] 正在调度采集专员(agent_code={agent_code})...")

            # 检查采集专员是否存在
            agent = AgentRepository.get_by_code(agent_code)
            if not agent:
                update_st("running", 40, 2,
                          {"name": "调度采集专员", "status": "warning", "progress": 50},
                          f"[调度] 采集专员 {agent_code} 不存在，使用基础模式")
                agent_name = "基础采集模式"
            else:
                agent_name = agent["name"]
                update_st("running", 40, 2,
                          {"name": "调度采集专员", "status": "completed", "progress": 100},
                          f"[调度] 采集专员 {agent_name}({agent_code}) 已就绪")

            # 步骤4: 执行网页抓取
            update_st("running", 50, 3, {"name": "执行网页抓取", "status": "running", "progress": 30},
                       "[抓取] 正在抓取目标网页...")

            import requests
            crawl_result = ""
            if source_url and source_url.startswith("http"):
                try:
                    resp = requests.get(source_url, timeout=20,
                                        headers={"User-Agent": "Mozilla/5.0"})
                    import re
                    text = re.sub(r'<[^>]+>', ' ', resp.text[:8000])
                    crawl_result = re.sub(r'\s+', ' ', text).strip()[:5000]
                    update_st("running", 65, 3,
                              {"name": "执行网页抓取", "status": "completed", "progress": 100},
                              f"[抓取] 网页抓取成功，获取内容 {len(crawl_result)} 字符")
                except Exception as e:
                    update_st("running", 65, 3,
                              {"name": "执行网页抓取", "status": "warning", "progress": 60},
                              f"[抓取] 网页抓取失败: {str(e)}，使用已有摘要数据")
                    crawl_result = f"标题: {title}\n摘要: {summary}"
            else:
                crawl_result = f"标题: {title}\n摘要: {summary}"
                update_st("running", 65, 3,
                          {"name": "执行网页抓取", "status": "completed", "progress": 100},
                          "[抓取] 无可用URL，使用已有数据")

            # 步骤5: AI智能解析（调用Agent执行深度分析）
            update_st("running", 75, 4, {"name": "AI智能解析", "status": "running", "progress": 30},
                       "[AI解析] 正在调用AI进行智能解析...")

            agent_result_text = ""
            if agent and agent["agent_type"] == "llm":
                # 构建采集分析提示
                user_input = (
                    f"请对以下内容进行深度采集和分析，提取关键信息：\n\n"
                    f"标题: {title}\n"
                    f"摘要: {summary}\n"
                    f"源URL: {source_url}\n"
                    f"网页内容: {crawl_result[:3000]}\n\n"
                    f"请以JSON格式返回分析结果，包含：\n"
                    f"1. keywords: 关键标签/关键词列表\n"
                    f"2. entities: 提到的实体（人名、地名、机构名等）\n"
                    f"3. category: 内容分类\n"
                    f"4. sentiment: 情感倾向(positive/negative/neutral)\n"
                    f"5. summary_zh: 中文摘要（200字以内）\n"
                    f"6. full_analysis: 完整分析"
                )
                result = AgentEngine.execute(agent_code, user_input)
                if result.get("success"):
                    agent_result_text = result.get("content", "")
                    DeepCollectionRepository.update_task(
                        task_id, agent_result=agent_result_text
                    )
                    update_st("running", 88, 4,
                              {"name": "AI智能解析", "status": "completed", "progress": 100},
                              f"[AI解析] AI解析完成")
                else:
                    agent_result_text = f"AI解析不可用: {result.get('error', '未知错误')}"
                    update_st("running", 85, 4,
                              {"name": "AI智能解析", "status": "warning", "progress": 60},
                              f"[AI解析] {agent_result_text}")
            else:
                # 无可用Agent，使用基础分析
                agent_result_text = json.dumps({
                    "keywords": [],
                    "entities": [],
                    "category": "未分类",
                    "sentiment": "neutral",
                    "summary_zh": summary or title,
                    "full_analysis": crawl_result[:3000]
                }, ensure_ascii=False)
                update_st("running", 85, 4,
                          {"name": "AI智能解析", "status": "completed", "progress": 100},
                          "[AI解析] 使用基础模式完成分析")

            # 步骤6: 保存结果
            update_st("running", 95, 5, {"name": "保存采集结果", "status": "running", "progress": 50},
                       "[保存] 正在保存深度采集结果...")

            result_data = json.dumps({
                "title": title,
                "summary": summary,
                "source_url": source_url,
                "crawled_content": crawl_result[:3000],
                "ai_analysis": agent_result_text,
                "analysis_time": __import__('datetime').datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }, ensure_ascii=False)

            DeepCollectionRepository.update_task(
                task_id,
                result_data=result_data,
                status="completed",
                progress=100
            )

            # 更新 warehouse_items 的 deep_collected 字段
            WarehouseRepository.save_deep_data(item_id, result_data)

            update_st("completed", 100, 5,
                      {"name": "保存采集结果", "status": "completed", "progress": 100},
                      "[保存] 深度采集结果已保存到数据库")

            return {"success": True, "task_id": task_id}

        except Exception as e:
            import traceback
            error_msg = f"{str(e)}\n{traceback.format_exc()}"
            DeepCollectionRepository.update_task(
                task_id, status="failed", error=error_msg, progress=0
            )
            DeepCollectionRepository.append_log(task_id, f"[错误] 采集失败: {str(e)}")
            return {"success": False, "task_id": task_id, "error": str(e)}

    @staticmethod
    def execute_batch(item_ids: list, task_type: str = "deep",
                      agent_code: str = "collector") -> list:
        """批量执行深度采集"""
        results = []
        for iid in item_ids:
            result = DeepCollectionEngine.execute_deep_collect(iid, task_type, agent_code)
            results.append(result)
        return results
