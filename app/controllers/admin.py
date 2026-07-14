import json
import tornado.web
from app.controllers.base import BaseHandler
from app.models.user import UserRepository
from app.models.role import RoleRepository
from app.models.function import FunctionRepository
from app.models.menu import MenuRepository
from app.models.watch_source import WatchSourceRepository, WatchEngine
from app.models.warehouse import WarehouseRepository
from app.models.model_engine import ModelEngineRepository
from app.models.agent import AgentRepository, AgentEngine
from app.models.deep_collection import DeepCollectionRepository, DeepCollectionEngine
from app.models.db import get_connection


# ═══════════════════════════════════════════
# 工具方法
# ═══════════════════════════════════════════

def json_response(handler, data, code=0, msg="ok"):
    handler.set_header("Content-Type", "application/json")
    handler.write(json.dumps({"code": code, "msg": msg, "data": data}, ensure_ascii=False))


def parse_json_body(handler):
    try:
        return json.loads(handler.request.body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return {}


# ═══════════════════════════════════════════
# 登录 / 首页
# ═══════════════════════════════════════════

class AdminLoginHandler(BaseHandler):
    def get(self):
        self.render("admin/login.html", title="后台登录", error=None)

    def post(self):
        username = self.get_body_argument("username", "")
        password = self.get_body_argument("password", "")

        if not username or not password:
            self.set_status(400)
            return self.render("admin/login.html", title="后台登录", error="请输入用户名和密码")

        if not UserRepository.verify_user(username, password):
            self.set_status(401)
            return self.render("admin/login.html", title="后台登录", error="用户名或密码不正确")

        user = UserRepository.get_user_by_username(username)
        if user["status"] == 0:
            self.set_status(403)
            return self.render("admin/login.html", title="后台登录", error="账号已被禁用")

        self.set_secure_cookie("username", username)
        self.set_secure_cookie("user_id", str(user["id"]))
        self.set_secure_cookie("role_id", str(user["role_id"] or 0))
        self.redirect("/admin/index")


class AdminLogoutHandler(BaseHandler):
    def post(self):
        self.clear_cookie("username")
        self.clear_cookie("user_id")
        self.redirect("/admin")


class AdminIndexHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        self.render("admin/index.html", title="后台管理首页", username=self.current_user)


# ═══════════════════════════════════════════
# 用户管理
# ═══════════════════════════════════════════

class AdminUserHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        self.render("admin/user_list.html", title="用户管理", username=self.current_user)


class AdminUserApiHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        page = int(self.get_query_argument("page", 1))
        page_size = int(self.get_query_argument("page_size", 20))
        keyword = self.get_query_argument("keyword", "")
        rows, total = UserRepository.get_list(page, page_size, keyword)
        json_response(self, {"rows": rows, "total": total})

    @tornado.web.authenticated
    def post(self):
        body = parse_json_body(self)
        username = body.get("username", "").strip()
        password = body.get("password", "123456")
        role_id = int(body.get("role_id", 1))

        if not username:
            return json_response(self, None, 1, "用户名不能为空")
        if UserRepository.get_user_by_username(username):
            return json_response(self, None, 1, "用户名已存在")

        ok = UserRepository.create_user(username, password, role_id)
        json_response(self, None, 0 if ok else 1, "创建成功" if ok else "创建失败")


class AdminUserDetailApiHandler(BaseHandler):
    @tornado.web.authenticated
    def put(self, user_id):
        body = parse_json_body(self)
        UserRepository.update_user(
            int(user_id),
            username=body.get("username"),
            password=body.get("password") or None,
            role_id=body.get("role_id"),
            status=body.get("status")
        )
        json_response(self, None, 0, "更新成功")

    @tornado.web.authenticated
    def delete(self, user_id):
        uid = int(user_id)
        if uid == 1:  # admin
            return json_response(self, None, 1, "超级管理员不允许删除")
        UserRepository.delete_user(uid)
        json_response(self, None, 0, "删除成功")

    @tornado.web.authenticated
    def patch(self, user_id):
        """切换启用/禁用"""
        uid = int(user_id)
        if uid == 1:
            return json_response(self, None, 1, "超级管理员不允许禁用自己")
        new_status = UserRepository.toggle_status(uid)
        json_response(self, {"status": new_status}, 0, "操作成功")


# ═══════════════════════════════════════════
# 角色管理
# ═══════════════════════════════════════════

class AdminRoleHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        self.render("admin/role_list.html", title="角色管理", username=self.current_user)


class AdminRoleApiHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        page = int(self.get_query_argument("page", 1))
        page_size = int(self.get_query_argument("page_size", 20))
        keyword = self.get_query_argument("keyword", "")
        rows, total = RoleRepository.get_list(page, page_size, keyword)
        json_response(self, {"rows": rows, "total": total})

    @tornado.web.authenticated
    def post(self):
        body = parse_json_body(self)
        name = body.get("name", "").strip()
        if not name:
            return json_response(self, None, 1, "角色名不能为空")
        rid = RoleRepository.create(name, body.get("description", ""))
        json_response(self, {"id": rid}, 0, "创建成功")


class AdminRoleDetailApiHandler(BaseHandler):
    @tornado.web.authenticated
    def put(self, role_id):
        rid = int(role_id)
        if RoleRepository.is_system_role(rid):
            return json_response(self, None, 1, "系统默认角色不允许编辑")
        body = parse_json_body(self)
        RoleRepository.update(rid, name=body.get("name"), description=body.get("description"))
        json_response(self, None, 0, "更新成功")

    @tornado.web.authenticated
    def delete(self, role_id):
        rid = int(role_id)
        if not RoleRepository.delete(rid):
            return json_response(self, None, 1, "系统默认角色不允许删除")
        json_response(self, None, 0, "删除成功")


class AdminRoleFunctionApiHandler(BaseHandler):
    """角色-功能关联"""
    @tornado.web.authenticated
    def get(self, role_id):
        func_ids = RoleRepository.get_role_functions(int(role_id))
        json_response(self, {"function_ids": func_ids})

    @tornado.web.authenticated
    def put(self, role_id):
        body = parse_json_body(self)
        RoleRepository.set_role_functions(int(role_id), body.get("function_ids", []))
        json_response(self, None, 0, "权限分配成功")


# ═══════════════════════════════════════════
# 功能管理
# ═══════════════════════════════════════════

class AdminFunctionHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        self.render("admin/function_list.html", title="功能管理", username=self.current_user)


class AdminFunctionApiHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        page = int(self.get_query_argument("page", 1))
        page_size = int(self.get_query_argument("page_size", 20))
        keyword = self.get_query_argument("keyword", "")
        rows, total = FunctionRepository.get_list(page, page_size, keyword)
        tree = FunctionRepository.get_tree()
        json_response(self, {"rows": rows, "total": total, "tree": tree})

    @tornado.web.authenticated
    def post(self):
        body = parse_json_body(self)
        fid = FunctionRepository.create(
            name=body.get("name", ""),
            icon=body.get("icon", ""),
            route=body.get("route", ""),
            parent_id=int(body.get("parent_id", 0)),
            sort_order=int(body.get("sort_order", 0)),
            status=int(body.get("status", 1))
        )
        json_response(self, {"id": fid}, 0, "创建成功")


class AdminFunctionDetailApiHandler(BaseHandler):
    @tornado.web.authenticated
    def put(self, func_id):
        body = parse_json_body(self)
        kwargs = {}
        for k in ["name", "icon", "route", "parent_id", "sort_order", "status"]:
            if k in body:
                kwargs[k] = body[k]
        FunctionRepository.update(int(func_id), **kwargs)
        json_response(self, None, 0, "更新成功")

    @tornado.web.authenticated
    def delete(self, func_id):
        if not FunctionRepository.delete(int(func_id)):
            return json_response(self, None, 1, "请先删除子功能")
        json_response(self, None, 0, "删除成功")

    @tornado.web.authenticated
    def patch(self, func_id):
        new_status = FunctionRepository.toggle_status(int(func_id))
        json_response(self, {"status": new_status}, 0, "操作成功")


# ═══════════════════════════════════════════
# 菜单管理
# ═══════════════════════════════════════════

class AdminMenuHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        self.render("admin/menu_list.html", title="菜单管理", username=self.current_user)


class AdminMenuApiHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        tree = MenuRepository.get_tree()
        json_response(self, {"tree": tree})

    @tornado.web.authenticated
    def post(self):
        """同步菜单（从 functions 表刷新）"""
        MenuRepository.sync_from_functions()
        json_response(self, None, 0, "菜单同步成功")


class AdminMenuDetailApiHandler(BaseHandler):
    @tornado.web.authenticated
    def put(self, menu_id):
        body = parse_json_body(self)
        MenuRepository.update_sort(
            int(menu_id),
            sort_order=body.get("sort_order", 0),
            parent_id=body.get("parent_id")
        )
        json_response(self, None, 0, "排序更新成功")

    @tornado.web.authenticated
    def patch(self, menu_id):
        body = parse_json_body(self)
        MenuRepository.update_visible(int(menu_id), body.get("visible", 1))
        json_response(self, None, 0, "可见性更新成功")


# ═══════════════════════════════════════════
# 其他管理页面（只渲染）
# ═══════════════════════════════════════════

class AdminDataHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        self.render("admin/data_list.html", title="数据管理", username=self.current_user)


class AdminCrawlerHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        self.render("admin/crawler_list.html", title="采集管理", username=self.current_user)


class AdminAgentHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        self.render("admin/agent_list.html", title="数字员工", username=self.current_user)


class AdminModelHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        self.render("admin/model_list.html", title="模型引擎", username=self.current_user)


class AdminDashboardHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        self.render("admin/dashboard.html", title="数智大屏", username=self.current_user)


class AdminOpinionHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        self.render("admin/opinion.html", title="舆情大屏", username=self.current_user)


# ═══════════════════════════════════════════
# 瞭望管理
# ═══════════════════════════════════════════

class AdminWatchHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        self.render("admin/watch.html", title="瞭望采集", username=self.current_user)


class AdminWatchApiHandler(BaseHandler):
    @tornado.web.authenticated
    def post(self):
        """执行采集"""
        body = parse_json_body(self)
        keyword = body.get("keyword", "").strip()
        source_ids = body.get("source_ids", [])
        page = int(body.get("page", 0))

        if not keyword:
            return json_response(self, None, 1, "请输入搜索关键词")
        if not source_ids:
            return json_response(self, None, 1, "请选择瞭望源")

        source_pns = body.get("source_pns", {})
        results = WatchEngine.search_multi(source_ids, keyword, page, source_pns)
        all_items = []
        for source_name, items in results.items():
            for item in items:
                item["source_name"] = source_name
                all_items.append(item)

        json_response(self, {"items": all_items, "total": len(all_items)})


# ═══════════════════════════════════════════
# 瞭望源管理
# ═══════════════════════════════════════════

class AdminWatchSourceHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        self.render("admin/watch_source_list.html", title="瞭望源管理", username=self.current_user)


class AdminWatchSourceApiHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        page = int(self.get_query_argument("page", 1))
        page_size = int(self.get_query_argument("page_size", 20))
        keyword = self.get_query_argument("keyword", "")
        rows, total = WatchSourceRepository.get_list(page, page_size, keyword)
        json_response(self, {"rows": rows, "total": total})

    @tornado.web.authenticated
    def post(self):
        body = parse_json_body(self)
        sid = WatchSourceRepository.create(
            name=body.get("name", ""),
            url_template=body.get("url_template", ""),
            method=body.get("method", "GET"),
            headers=body.get("headers", "{}"),
            description=body.get("description", ""),
            status=int(body.get("status", 1))
        )
        json_response(self, {"id": sid}, 0, "创建成功")


class AdminWatchSourceDetailApiHandler(BaseHandler):
    @tornado.web.authenticated
    def put(self, source_id):
        body = parse_json_body(self)
        kwargs = {}
        for k in ["name", "url_template", "method", "headers", "status", "description"]:
            if k in body:
                kwargs[k] = body[k]
        WatchSourceRepository.update(int(source_id), **kwargs)
        json_response(self, None, 0, "更新成功")

    @tornado.web.authenticated
    def delete(self, source_id):
        WatchSourceRepository.delete(int(source_id))
        json_response(self, None, 0, "删除成功")


class AdminWatchTestApiHandler(BaseHandler):
    """测试瞭望源是否可用"""
    @tornado.web.authenticated
    def post(self):
        body = parse_json_body(self)
        source_id = int(body.get("source_id", 0))
        keyword = body.get("keyword", "测试").strip()
        items = WatchEngine.search(source_id, keyword, page=0)
        json_response(self, {"items": items, "count": len(items)})


# ═══════════════════════════════════════════
# 数据仓库
# ═══════════════════════════════════════════

class AdminWarehouseHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        self.render("admin/warehouse_list.html", title="数据仓库", username=self.current_user)


class AdminWarehouseApiHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        page = int(self.get_query_argument("page", 1))
        page_size = int(self.get_query_argument("page_size", 20))
        keyword = self.get_query_argument("keyword", "")
        rows, total = WarehouseRepository.get_list(page, page_size, keyword)
        json_response(self, {"rows": rows, "total": total})

    @tornado.web.authenticated
    def delete(self):
        body = parse_json_body(self)
        ids = body.get("ids", [])
        for iid in ids:
            WarehouseRepository.delete(int(iid))
        json_response(self, None, 0, "删除成功")


class AdminWarehouseSaveApiHandler(BaseHandler):
    """从瞭望采集保存数据到仓库"""
    @tornado.web.authenticated
    def post(self):
        body = parse_json_body(self)
        items = body.get("items", [])
        if not items:
            return json_response(self, None, 1, "无数据")
        saved = WarehouseRepository.save_items(items)
        json_response(self, {"saved": saved}, 0, f"成功保存 {saved} 条")


class AdminWarehouseDetailApiHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self, item_id):
        with get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM warehouse_items WHERE id = ?", (int(item_id),)
            ).fetchone()
        json_response(self, dict(row) if row else {})

    @tornado.web.authenticated
    def delete(self, item_id):
        WarehouseRepository.delete(int(item_id))
        json_response(self, None, 0, "删除成功")

    @tornado.web.authenticated
    def patch(self, item_id):
        """标记深度采集"""
        WarehouseRepository.mark_deep_collected(int(item_id))
        json_response(self, None, 0, "已标记")


# ═══════════════════════════════════════════
# 深度采集
# ═══════════════════════════════════════════

class AdminDeepCollectApiHandler(BaseHandler):
    """深度采集 — 启动任务"""
    def check_xsrf_cookie(self):
        pass

    @tornado.web.authenticated
    def post(self):
        body = parse_json_body(self)
        item_id = int(body.get("item_id", 0))
        task_type = body.get("task_type", "deep")
        agent_code = body.get("agent_code", "collector")

        if not item_id:
            return json_response(self, None, 1, "缺少 item_id")

        result = DeepCollectionEngine.execute_deep_collect(item_id, task_type, agent_code)
        code = 0 if result.get("success") else 1
        json_response(self, result, code, "采集完成" if result.get("success") else result.get("error"))


class AdminDeepCollectBatchApiHandler(BaseHandler):
    """深度采集 — 批量启动"""
    def check_xsrf_cookie(self):
        pass

    @tornado.web.authenticated
    def post(self):
        body = parse_json_body(self)
        item_ids = body.get("item_ids", [])
        task_type = body.get("task_type", "deep")
        agent_code = body.get("agent_code", "collector")

        if not item_ids:
            return json_response(self, None, 1, "缺少 item_ids")

        results = DeepCollectionEngine.execute_batch(item_ids, task_type, agent_code)
        json_response(self, {"results": results}, 0, f"批量采集完成，共 {len(results)} 项")


class AdminDeepCollectTaskApiHandler(BaseHandler):
    """深度采集 — 获取任务状态"""
    @tornado.web.authenticated
    def get(self, task_id):
        task = DeepCollectionRepository.get_task(int(task_id))
        if not task:
            return json_response(self, None, 1, "任务不存在")
        # 解析 JSON 字段
        for field in ["steps", "result_data"]:
            try:
                if task.get(field):
                    task[field] = __import__('json').loads(task[field])
            except (__import__('json').JSONDecodeError, TypeError):
                pass
        json_response(self, task, 0, "ok")


class AdminDeepCollectResultApiHandler(BaseHandler):
    """深度采集 — 获取数据项的采集结果"""
    @tornado.web.authenticated
    def get(self, item_id):
        task = DeepCollectionRepository.get_latest_task_by_item(int(item_id))
        if not task:
            return json_response(self, None, 1, "暂无采集数据")
        # 解析 result_data
        result_data = task.get("result_data", "")
        try:
            result_data = __import__('json').loads(result_data) if result_data else {}
        except (__import__('json').JSONDecodeError, TypeError):
            pass
        json_response(self, {
            "task": task,
            "result_data": result_data
        }, 0, "ok")


class AdminDeepCollectTasksApiHandler(BaseHandler):
    """深度采集 — 获取数据项的所有任务"""
    @tornado.web.authenticated
    def get(self, item_id):
        tasks = DeepCollectionRepository.get_tasks_by_item(int(item_id))
        json_response(self, {"tasks": tasks}, 0, "ok")
# ═══════════════════════════════════════════
# 模型引擎（追加到 admin.py）
# ═══════════════════════════════════════════

class AdminModelEngineHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        self.render("admin/model_engine.html", title="模型引擎", username=self.current_user)


class AdminModelEngineApiHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        page = int(self.get_query_argument("page", 1))
        page_size = int(self.get_query_argument("page_size", 6))
        keyword = self.get_query_argument("keyword", "")
        model_type = self.get_query_argument("model_type", "")
        rows, total = ModelEngineRepository.get_list(page, page_size, keyword, model_type)
        json_response(self, {"rows": rows, "total": total})

    @tornado.web.authenticated
    def post(self):
        body = parse_json_body(self)
        eid = ModelEngineRepository.create(**body)
        json_response(self, {"id": eid}, 0, "创建成功")


class AdminModelEngineDetailApiHandler(BaseHandler):
    @tornado.web.authenticated
    def put(self, engine_id):
        body = parse_json_body(self)
        ModelEngineRepository.update(int(engine_id), **body)
        json_response(self, None, 0, "更新成功")

    @tornado.web.authenticated
    def delete(self, engine_id):
        ModelEngineRepository.delete(int(engine_id))
        json_response(self, None, 0, "删除成功")


class AdminModelEngineChatHandler(BaseHandler):
    """SSE 流式对话"""
    def check_xsrf_cookie(self):
        """SSE 流式接口跳过 XSRF 检查（已有 @authenticated 认证）"""
        pass

    @tornado.web.authenticated
    async def post(self):
        body = parse_json_body(self)
        engine_id = int(body.get("engine_id", 0))
        message = body.get("message", "")
        history = body.get("history", [])

        if not engine_id or not message:
            return json_response(self, None, 1, "参数错误")

        engine = ModelEngineRepository.get_by_id(engine_id)
        if not engine:
            return json_response(self, None, 1, "模型不存在")

        messages = [{"role": "system", "content": engine["system_prompt"]}]
        messages.extend(history)
        messages.append({"role": "user", "content": message})

        self.set_header("Content-Type", "text/event-stream")
        self.set_header("Cache-Control", "no-cache")
        self.set_header("Connection", "keep-alive")

        for chunk in ModelEngineRepository.chat_stream(engine_id, messages):
            self.write(chunk)
            await self.flush()
# 数字员工 handlers（追加到 admin.py）

class AdminAgentHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        self.render("admin/agent_list.html", title="数字员工", username=self.current_user)


class AdminAgentApiHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        page = int(self.get_query_argument("page", 1))
        page_size = int(self.get_query_argument("page_size", 20))
        keyword = self.get_query_argument("keyword", "")
        agent_type = self.get_query_argument("agent_type", "")
        rows, total = AgentRepository.get_list(page, page_size, keyword, agent_type)
        # 获取可用模型列表供前端选择
        models = ModelEngineRepository.get_all_enabled()
        json_response(self, {"rows": rows, "total": total, "models": models})

    @tornado.web.authenticated
    def post(self):
        body = parse_json_body(self)
        aid = AgentRepository.create(**body)
        json_response(self, {"id": aid}, 0, "创建成功")


class AdminAgentDetailApiHandler(BaseHandler):
    @tornado.web.authenticated
    def put(self, agent_id):
        body = parse_json_body(self)
        # 去掉前端表单可能传入的 agent_id（隐藏字段），避免重复参数
        body.pop('agent_id', None)
        AgentRepository.update(int(agent_id), **body)
        json_response(self, None, 0, "更新成功")

    @tornado.web.authenticated
    def delete(self, agent_id):
        AgentRepository.delete(int(agent_id))
        json_response(self, None, 0, "删除成功")


class AdminAgentExecuteHandler(BaseHandler):
    """@调度执行接口"""
    def check_xsrf_cookie(self):
        """API 跳过 XSRF（已有 @authenticated 认证）"""
        pass

    @tornado.web.authenticated
    def post(self):
        body = parse_json_body(self)
        agent_code = body.get("agent_code", "").strip()
        user_input = body.get("input", "").strip()
        context = body.get("context", {})

        if not agent_code or not user_input:
            return json_response(self, None, 1, "缺少参数: agent_code 或 input")

        result = AgentEngine.execute(agent_code, user_input, context)
        code = 0 if result.get("success") else 1
        json_response(self, result, code, "执行完成" if result.get("success") else result.get("error"))
