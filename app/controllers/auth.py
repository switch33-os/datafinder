import tornado.web
from app.controllers.base import BaseHandler
from app.models.user import UserRepository

class LoginHandler(BaseHandler):
    def get(self):
        self.render("login.html", title="用户登录", error=None)

    def post(self):
        # 修复1：引号位置错误，导致参数名变成 "username," 而不是 "username"
        username = self.get_body_argument("username","")
        password = self.get_body_argument("password","")
        
        # 校验用户名和密码是否为空
        if not username or not password:
            self.set_status(400)
            # 修复2：login.html 写成了 "1ogin.html"（数字1 而不是字母 l）
            return self.render("login.html", title="用户登录", error="请输入用户名和密码")
        
        # 验证用户身份
        if not UserRepository.verify_user(username, password):
            self.set_status(401)
            return self.render("login.html", title="用户登录", error="用户名或密码不正确")
        
        # 登录成功，设置安全 Cookie
        self.set_secure_cookie("username", username)
        self.redirect("/index")

class RegisterHandler(BaseHandler):
    def get(self):
        self.render("register.html", title="用户注册", error=None)

    def post(self):
        username = self.get_body_argument("username", "")
        password = self.get_body_argument("password", "")
        password_confirm = self.get_body_argument("password_confirm", "")

        if not username or not password:
            self.set_status(400)
            return self.render("register.html", title="用户注册", error="请填写用户名和密码")

        if password != password_confirm:
            self.set_status(400)
            return self.render("register.html", title="用户注册", error="两次密码不一致")

        if UserRepository.get_user_by_username(username):
            self.set_status(400)
            return self.render("register.html", title="用户注册", error="用户名已存在")

        if UserRepository.create_user(username, password):
            self.set_secure_cookie("username", username)
            self.redirect("/index")
        else:
            self.set_status(500)
            return self.render("register.html", title="用户注册", error="注册失败，请稍后重试")


class LogoutHandler(BaseHandler):
    def post(self):
        # 清除登录 Cookie
        self.clear_cookie("username")
        self.redirect("/")