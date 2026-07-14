"""
controller 公共基础类
在tornado中
每个url对应一个requesthandler,可以理解成是一个controller
"""
import tornado.web

class BaseHandler(tornado.web.RequestHandler):
	def get_current_user(self):
		username=self.get_secure_cookie("username")
		if not username:
			return None
		return username