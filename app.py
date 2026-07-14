import os
import tornado.ioloop
import tornado.web
from tornado.httpserver import HTTPServer

from app.controllers.auth import LoginHandler, LogoutHandler
from app.controllers.home import IndexHandler
from app.controllers.admin import (
    AdminLoginHandler, AdminLogoutHandler, AdminIndexHandler,
    AdminUserHandler, AdminRoleHandler, AdminMenuHandler,
    AdminDataHandler, AdminCrawlerHandler, AdminAgentHandler,
    AdminModelHandler, AdminDashboardHandler, AdminOpinionHandler
)
from app.controllers.websocket import WebSocketHandler
from app.models.db import init_db

def webapp():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    settings = dict(
        template_path=os.path.join(base_dir, "app", "templates"),
        static_path=os.path.join(base_dir, "app", "static"),
        cookie_secret="datafinderagentos-token",
        login_url="/",
        xsrf_cookies=True,
        debug=True,
        autoreload=True
    )
    
    return tornado.web.Application([
        ###########################################
        # 用户侧-前台路由 (http://xxx/)
        ###########################################
        
        (r"/", LoginHandler),
        (r"/logout", LogoutHandler),
        (r"/index", IndexHandler),
        (r"/ws", WebSocketHandler),
        
        ###########################################
        # 管理侧-后台路由 (http://xxx/admin/)
        ###########################################
        
        (r"/admin", AdminLoginHandler),
        (r"/admin/logout", AdminLogoutHandler),
        (r"/admin/index", AdminIndexHandler),
        
        (r"/admin/users", AdminUserHandler),
        (r"/admin/roles", AdminRoleHandler),
        (r"/admin/menus", AdminMenuHandler),
        
        (r"/admin/data", AdminDataHandler),
        (r"/admin/crawler", AdminCrawlerHandler),
        (r"/admin/agent", AdminAgentHandler),
        (r"/admin/model", AdminModelHandler),
        
        (r"/admin/dashboard", AdminDashboardHandler),
        (r"/admin/opinion", AdminOpinionHandler),
    ], **settings)

if __name__ == '__main__':
    init_db()
    app = webapp()
    server = HTTPServer(app)
    server.listen(10010)
    print("Server Started: http://localhost:10010/", flush=True)
    tornado.ioloop.IOLoop.current().start()