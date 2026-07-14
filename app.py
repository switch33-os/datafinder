import tornado.ioloop
import tornado.web
from tornado.httpserver import HTTPServer

from app.controllers.auth import LoginHandler, LogoutHandler, RegisterHandler
from app.controllers.home import IndexHandler
from app.controllers.admin import (
    AdminLoginHandler, AdminLogoutHandler, AdminIndexHandler,
    AdminUserHandler, AdminUserApiHandler, AdminUserDetailApiHandler,
    AdminRoleHandler, AdminRoleApiHandler, AdminRoleDetailApiHandler,
    AdminRoleFunctionApiHandler,
    AdminFunctionHandler, AdminFunctionApiHandler, AdminFunctionDetailApiHandler,
    AdminMenuHandler, AdminMenuApiHandler, AdminMenuDetailApiHandler,
    AdminDataHandler, AdminCrawlerHandler, AdminAgentHandler,
    AdminModelEngineHandler, AdminDashboardHandler, AdminOpinionHandler,
    AdminWatchHandler, AdminWatchApiHandler,
    AdminWatchSourceHandler, AdminWatchSourceApiHandler,
    AdminWatchSourceDetailApiHandler, AdminWatchTestApiHandler,
    AdminWarehouseHandler, AdminWarehouseApiHandler,
    AdminWarehouseSaveApiHandler, AdminWarehouseDetailApiHandler,
    AdminModelEngineApiHandler,
    AdminModelEngineDetailApiHandler, AdminModelEngineChatHandler,
    AdminAgentHandler, AdminAgentApiHandler,
    AdminAgentDetailApiHandler, AdminAgentExecuteHandler,
    AdminDeepCollectApiHandler, AdminDeepCollectBatchApiHandler,
    AdminDeepCollectTaskApiHandler, AdminDeepCollectResultApiHandler,
    AdminDeepCollectTasksApiHandler
)
from app.controllers.websocket import WebSocketHandler
from app.models.db import init_db
from config.settings import (
    DEBUG, SECRET_KEY, PORT, TEMPLATE_PATH, STATIC_PATH,
    LOGIN_URL, MAX_CONTENT_LENGTH
)
from config.security import SECURITY_HEADERS


def webapp():
    settings = dict(
        template_path=str(TEMPLATE_PATH),
        static_path=str(STATIC_PATH),
        cookie_secret=SECRET_KEY,
        login_url=LOGIN_URL,
        xsrf_cookies=True,
        debug=DEBUG,
        autoreload=DEBUG,
    )

    return tornado.web.Application([

        # ═══════════════════════════════════════
        # 前台
        # ═══════════════════════════════════════
        (r"/", LoginHandler),
        (r"/logout", LogoutHandler),
        (r"/register", RegisterHandler),
        (r"/index", IndexHandler),
        (r"/ws", WebSocketHandler),

        # ═══════════════════════════════════════
        # 后台 - 页面
        # ═══════════════════════════════════════
        (r"/admin", AdminLoginHandler),
        (r"/admin/logout", AdminLogoutHandler),
        (r"/admin/index", AdminIndexHandler),

        (r"/admin/users", AdminUserHandler),
        (r"/admin/roles", AdminRoleHandler),
        (r"/admin/functions", AdminFunctionHandler),
        (r"/admin/menus", AdminMenuHandler),

        (r"/admin/data", AdminDataHandler),
        (r"/admin/crawler", AdminCrawlerHandler),
        (r"/admin/agent", AdminAgentHandler),
        (r"/admin/model", AdminModelEngineHandler),
        (r"/admin/dashboard", AdminDashboardHandler),
        (r"/admin/opinion", AdminOpinionHandler),
        (r"/admin/watch", AdminWatchHandler),
        (r"/admin/watch_sources", AdminWatchSourceHandler),

        # ═══════════════════════════════════════
        # 后台 - 用户 API
        # ═══════════════════════════════════════
        (r"/admin/api/users", AdminUserApiHandler),
        (r"/admin/api/users/(\d+)", AdminUserDetailApiHandler),

        # ═══════════════════════════════════════
        # 后台 - 角色 API
        # ═══════════════════════════════════════
        (r"/admin/api/roles", AdminRoleApiHandler),
        (r"/admin/api/roles/(\d+)", AdminRoleDetailApiHandler),
        (r"/admin/api/roles/(\d+)/functions", AdminRoleFunctionApiHandler),

        # ═══════════════════════════════════════
        # 后台 - 功能 API
        # ═══════════════════════════════════════
        (r"/admin/api/functions", AdminFunctionApiHandler),
        (r"/admin/api/functions/(\d+)", AdminFunctionDetailApiHandler),

        # ═══════════════════════════════════════
        # 后台 - 菜单 API
        # ═══════════════════════════════════════
        (r"/admin/api/menus", AdminMenuApiHandler),
        (r"/admin/api/menus/(\d+)", AdminMenuDetailApiHandler),

        # ═══════════════════════════════════════
        # 后台 - 瞭望 API
        # ═══════════════════════════════════════
        (r"/admin/api/watch/search", AdminWatchApiHandler),
        (r"/admin/api/watch/test", AdminWatchTestApiHandler),
        (r"/admin/api/watch_sources", AdminWatchSourceApiHandler),
        (r"/admin/api/watch_sources/(\d+)", AdminWatchSourceDetailApiHandler),

        # ═══════════════════════════════════════
        # 后台 - 数据仓库 API
        # ═══════════════════════════════════════
        (r"/admin/warehouse", AdminWarehouseHandler),
        (r"/admin/api/warehouse", AdminWarehouseApiHandler),
        (r"/admin/api/warehouse/save", AdminWarehouseSaveApiHandler),
        (r"/admin/api/warehouse/(\d+)", AdminWarehouseDetailApiHandler),

        # ═══════════════════════════════════════
        # 后台 - 深度采集 API
        # ═══════════════════════════════════════
        (r"/admin/api/warehouse/deep-collect", AdminDeepCollectApiHandler),
        (r"/admin/api/warehouse/deep-collect/batch", AdminDeepCollectBatchApiHandler),
        (r"/admin/api/warehouse/deep-collect/task/(\d+)", AdminDeepCollectTaskApiHandler),
        (r"/admin/api/warehouse/deep-collect/result/(\d+)", AdminDeepCollectResultApiHandler),
        (r"/admin/api/warehouse/deep-collect/tasks/(\d+)", AdminDeepCollectTasksApiHandler),
        (r"/admin/api/models", AdminModelEngineApiHandler),
        (r"/admin/api/models/(\d+)", AdminModelEngineDetailApiHandler),
        (r"/admin/api/models/chat", AdminModelEngineChatHandler),

        # ═══════════════════════════════════════
        # 后台 - 数字员工 API
        # ═══════════════════════════════════════
        (r"/admin/api/agents", AdminAgentApiHandler),
        (r"/admin/api/agents/(\d+)", AdminAgentDetailApiHandler),
        (r"/admin/api/agents/execute", AdminAgentExecuteHandler),

    ], **settings)


if __name__ == '__main__':
    init_db()
    app = webapp()
    app.settings.setdefault("header_overrides", SECURITY_HEADERS)
    server = HTTPServer(app, max_buffer_size=MAX_CONTENT_LENGTH)
    server.listen(PORT)
    print(f"Server Started: http://localhost:{PORT}/", flush=True)
    print(f"Admin: http://localhost:{PORT}/admin", flush=True)
    tornado.ioloop.IOLoop.current().start()
