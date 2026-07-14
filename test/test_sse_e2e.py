"""端到端测试：登录 -> /index 获取新 xsrf -> SSE 对话"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.models.db import init_db, get_connection
init_db()

with get_connection() as conn:
    models = conn.execute("SELECT id, name, model_id, api_base, api_key, is_default FROM model_engines WHERE status=1").fetchall()
if not models:
    print("[FAIL] 没有启用的模型引擎")
    sys.exit(1)

print(f"[OK] 找到 {len(models)} 个模型引擎")

import importlib.util
spec = importlib.util.spec_from_file_location('main_app', os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'app.py'))
app_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(app_module)

from tornado.httpserver import HTTPServer
from tornado.ioloop import IOLoop
from tornado.httpclient import AsyncHTTPClient, HTTPRequest
from tornado import gen

app = app_module.webapp()
server = HTTPServer(app)
port = 10102
server.listen(port)

# cookie 存储器
cookie_jar = {}

def update_cookies(headers):
    for c in headers.get_list('Set-Cookie'):
        parts = c.split(';')[0]
        if '=' in parts:
            k, v = parts.split('=', 1)
            cookie_jar[k] = v

def cookie_str():
    return '; '.join([f'{k}={v}' for k, v in cookie_jar.items()])

@gen.coroutine
def test():
    client = AsyncHTTPClient()

    # 1. 获取登录页
    r = yield client.fetch(f'http://localhost:{port}/')
    update_cookies(r.headers)
    print(f"[1] 登录页: {r.code}, _xsrf cookie: {'yes' if '_xsrf' in cookie_jar else 'no'}")

    # 2. 登录（带 cookie + body xsrf）
    login_req = HTTPRequest(
        f'http://localhost:{port}/',
        method='POST',
        headers={'Cookie': cookie_str()},
        body=f'username=admin&password=admin123&_xsrf={cookie_jar.get("_xsrf", "")}',
        follow_redirects=False
    )
    r = yield client.fetch(login_req, raise_error=False)
    update_cookies(r.headers)
    print(f"[2] 登录: {r.code}, username cookie: {'yes' if 'username' in cookie_jar else 'no'}")

    if r.code != 302:
        print(f"[FAIL] 登录失败")
        IOLoop.current().stop()
        return

    # 3. 访问 /index（获取刷新后的 _xsrf cookie）
    index_req = HTTPRequest(
        f'http://localhost:{port}/index',
        headers={'Cookie': cookie_str()},
        follow_redirects=False
    )
    r = yield client.fetch(index_req, raise_error=False)
    update_cookies(r.headers)
    print(f"[3] /index: {r.code}, body_size={len(r.body)}, _xsrf cookie: {'yes' if '_xsrf' in cookie_jar else 'no'}")

    # 4. 调 SSE 对话接口
    model_id = models[0]['id']
    print(f"\n[4] SSE POST /admin/api/models/chat  engine_id={model_id}")
    sse_req = HTTPRequest(
        f'http://localhost:{port}/admin/api/models/chat',
        method='POST',
        headers={
            'Content-Type': 'application/json',
            'Cookie': cookie_str(),
            'X-Xsrftoken': cookie_jar.get('_xsrf', '')
        },
        body=f'{{"engine_id":{model_id},"message":"你好，用一句话回复","history":[]}}',
        request_timeout=30
    )
    r = yield client.fetch(sse_req, raise_error=False)
    print(f"[4] SSE 响应: {r.code}")

    if r.code == 200:
        body = r.body.decode('utf-8', errors='replace')
        data_lines = [l for l in body.split('\n') if l.startswith('data: ')]
        print(f"    data 行数: {len(data_lines)}")
        for dl in data_lines[:3]:
            print(f"    {dl[:120]}")
        if data_lines:
            content = ''.join(d[6:] for d in data_lines if not d[6:].startswith('['))
            print(f"\n[OK] 对话响应: {content[:200]}")
        else:
            print(f"\n[FAIL] 无 data: 行")
            print(f"    原始: {body[:500]}")
    else:
        err = r.body.decode('utf-8', errors='replace')[:500]
        print(f"[FAIL] SSE 端点返回 {r.code}")
        print(f"    {err}")

    IOLoop.current().stop()

IOLoop.current().add_callback(test)
IOLoop.current().start()
