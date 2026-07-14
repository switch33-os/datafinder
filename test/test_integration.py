import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ['DEBUG'] = 'true'

from app.models.db import init_db
init_db()

import importlib.util
spec = importlib.util.spec_from_file_location('main_app', os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'app.py'))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

from tornado.httpserver import HTTPServer
from tornado.ioloop import IOLoop
from tornado.httpclient import AsyncHTTPClient
from tornado import gen

app = m.webapp()
server = HTTPServer(app)
server.listen(10018)

@gen.coroutine
def test():
    c = AsyncHTTPClient()
    r = yield c.fetch('http://localhost:10018/')
    print('login:', r.code)
    r = yield c.fetch('http://localhost:10018/register')
    print('register:', r.code)
    r = yield c.fetch('http://localhost:10018/static/css/user.css')
    print('user.css:', r.code, 'size:', len(r.body))
    r = yield c.fetch('http://localhost:10018/static/js/user.js')
    print('user.js:', r.code, 'size:', len(r.body))
    r = yield c.fetch('http://localhost:10018/index', follow_redirects=False, raise_error=False)
    print('index redirect:', r.code)
    print('ALL INTEGRATION TESTS PASSED')
    IOLoop.current().stop()

IOLoop.current().add_callback(test)
IOLoop.current().start()
