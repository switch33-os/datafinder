import tornado.web
from app.controllers.base import BaseHandler

class AdminLoginHandler(BaseHandler):
    def get(self):
        self.render("admin/login.html", title="后台登录", error=None)
    
    def post(self):
        username = self.get_body_argument("username", "")
        password = self.get_body_argument("password", "")
        
        if not username or not password:
            self.set_status(400)
            return self.render("admin/login.html", title="后台登录", error="请输入用户名和密码")
        
        if username == "admin" and password == "admin123":
            self.set_secure_cookie("admin_username", username)
            self.redirect("/admin/index")
        else:
            self.set_status(401)
            return self.render("admin/login.html", title="后台登录", error="用户名或密码不正确")

class AdminLogoutHandler(BaseHandler):
    def post(self):
        self.clear_cookie("admin_username")
        self.redirect("/admin")

class AdminIndexHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        self.render("admin/index.html", title="后台管理首页", username=self.current_user)

class AdminUserHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        self.render("admin/user_list.html", title="用户管理", username=self.current_user)

class AdminRoleHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        self.render("admin/role_list.html", title="角色管理", username=self.current_user)

class AdminMenuHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        self.render("admin/menu_list.html", title="菜单管理", username=self.current_user)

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