# 项目模板定义

## 文件结构模板

### 项目根目录
```
datafinder/
├── app.py                    # 主入口文件
├── config/                   # 配置文件目录
│   ├── __init__.py
│   ├── settings.py           # 基础配置（端口、路径、密钥等）
│   └── security.py           # 安全配置（OWASP策略、安全响应头等）
├── database/                 # 数据库文件目录
│   └── finderos.db           # SQLite数据库文件
├── app/                      # 应用核心目录
│   ├── __init__.py           # 应用包初始化
│   ├── controllers/          # 控制器目录
│   │   ├── __init__.py
│   │   ├── base.py           # 基础控制器
│   │   ├── auth.py           # 用户认证控制器
│   │   ├── home.py           # 用户首页控制器
│   │   ├── admin.py          # 后台管理控制器（待创建）
│   │   └── websocket.py      # WebSocket控制器（待创建）
│   ├── models/               # 模型目录
│   │   ├── __init__.py
│   │   ├── db.py             # 数据库连接管理
│   │   ├── user.py           # 用户模型
│   │   ├── llm.py            # 大模型服务（待创建）
│   │   ├── chat.py           # 对话历史模型（待创建）
│   │   └── role.py           # 角色权限模型（待创建）
│   ├── static/               # 静态资源目录
│   │   ├── css/              # 样式文件
│   │   │   └── base.css
│   │   ├── dist/             # UI框架组件包
│   │   │   ├── bootstrap-5.3.8-dist/  # Bootstrap组件
│   │   │   └── layui/        # Layui组件
│   │   └── js/               # JavaScript文件
│   │       └── base.js
│   └── templates/            # 模板目录
│       ├── base.html         # 用户侧基础模板
│       ├── login.html        # 用户登录页面
│       ├── register.html     # 用户注册页面（待创建）
│       ├── index.html        # 用户首页（智能对话页面）
│       └── admin/            # 后台管理模板目录
│           ├── base.html     # 后台基础模板（待创建）
│           ├── login.html    # 后台登录页面（待创建）
│           ├── index.html    # 后台首页（待创建）
│           ├── user_list.html# 用户管理页面（待创建）
│           └── role_list.html# 角色管理页面（待创建）
├── docs/                     # 文档目录
├── test/                     # 测试目录
└── venv/                     # 虚拟环境目录
```

## 代码模板

### Controller模板
```python
import tornado.web
from app.controllers.base import BaseHandler

class ExampleHandler(BaseHandler):
    def get(self):
        # GET请求处理逻辑
        self.render("example.html", title="示例页面")
    
    def post(self):
        # POST请求处理逻辑
        pass
```

### WebSocket控制器模板
```python
import json
import tornado.websocket
from app.controllers.base import BaseHandler

class WebSocketHandler(BaseHandler, tornado.websocket.WebSocketHandler):
    def open(self):
        # WebSocket连接建立时调用
        # 验证用户登录状态
        if not self.current_user:
            self.close()
            return
    
    def on_message(self, message):
        # 接收到消息时调用
        try:
            data = json.loads(message)
            message_type = data.get("type")
            
            if message_type == "ping":
                self.write_message({"type": "pong"})
            elif message_type == "chat":
                # 处理聊天消息
                pass
        except json.JSONDecodeError:
            pass
    
    def on_close(self):
        # WebSocket连接关闭时调用
        pass
    
    def check_origin(self, origin):
        # 允许跨域（根据需要配置）
        return True
```

### Model模板
```python
from app.models.db import get_connection

class ExampleRepository:
    @staticmethod
    def get_item(id: int):
        with get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM table WHERE id = ?",
                (id,)
            ).fetchone()
        return row
```

### LLM大模型服务模板
```python
import os
from openai import OpenAI

class LLMService:
    def __init__(self):
        self.client = OpenAI(
            api_key=os.getenv("OPENAI_API_KEY"),
            base_url=os.getenv("OPENAI_BASE_URL")
        )
    
    def chat_completion(self, messages: list, stream: bool = False):
        """
        调用OpenAI API进行对话
        
        Args:
            messages: 对话历史列表，格式为 [{"role": "user", "content": "..."}]
            stream: 是否启用流式响应
        
        Returns:
            如果stream=True，返回生成器；否则返回完整响应
        """
        response = self.client.chat.completions.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4o"),
            messages=messages,
            stream=stream,
            temperature=0.7
        )
        
        if stream:
            return response
        return response.choices[0].message.content
    
    def truncate_messages(self, messages: list, max_tokens: int = 4096) -> list:
        """
        截断对话历史，避免超出模型上下文限制
        
        Args:
            messages: 对话历史列表
            max_tokens: 最大token数
        
        Returns:
            截断后的对话历史
        """
        total_tokens = 0
        truncated = []
        
        for message in reversed(messages):
            content_length = len(message.get("content", ""))
            if total_tokens + content_length <= max_tokens:
                truncated.insert(0, message)
                total_tokens += content_length
            else:
                break
        
        return truncated
```

### HTML模板
```html
{% extends "base.html" %}

{% block body %}
<!-- 页面内容 -->
{% end %}
```

### Layui页面模板
```html
{% extends "base.html" %}

{% block body %}
<div class="layui-container">
    <div class="layui-row">
        <div class="layui-col-md12">
            <h2 class="layui-title">{{ title }}</h2>
        </div>
    </div>
    
    <form class="layui-form" action="" method="post">
        {% module xsrf_form_html() %}
        <div class="layui-form-item">
            <label class="layui-form-label">用户名</label>
            <div class="layui-input-block">
                <input type="text" name="username" lay-verify="required" placeholder="请输入用户名" autocomplete="off" class="layui-input">
            </div>
        </div>
        <div class="layui-form-item">
            <label class="layui-form-label">密码</label>
            <div class="layui-input-block">
                <input type="password" name="password" lay-verify="required" placeholder="请输入密码" autocomplete="off" class="layui-input">
            </div>
        </div>
        <div class="layui-form-item">
            <div class="layui-input-block">
                <button class="layui-btn" lay-submit lay-filter="formDemo">提交</button>
            </div>
        </div>
    </form>
</div>

<script>
layui.use(['form'], function(){
    var form = layui.form;
    
    form.on('submit(formDemo)', function(data){
        // 表单提交逻辑
        return true;
    });
});
</script>
{% end %}
```

### WebSocket客户端模板
```javascript
var ws = null;
var reconnectInterval = 5000;

function connectWebSocket() {
    var protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    ws = new WebSocket(protocol + '//' + window.location.host + '/ws');
    
    ws.onopen = function() {
        console.log('WebSocket连接已建立');
        // 发送心跳
        setInterval(function() {
            if (ws && ws.readyState === WebSocket.OPEN) {
                ws.send(JSON.stringify({type: 'ping'}));
            }
        }, 30000);
    };
    
    ws.onmessage = function(event) {
        var data = JSON.parse(event.data);
        
        switch(data.type) {
            case 'pong':
                // 心跳响应
                break;
            case 'chat':
                // 处理聊天消息
                appendMessage(data.content);
                break;
            case 'stream':
                // 处理流式响应
                appendStream(data.content);
                break;
            case 'error':
                // 处理错误
                console.error(data.message);
                break;
        }
    };
    
    ws.onclose = function() {
        console.log('WebSocket连接已关闭，正在重连...');
        setTimeout(connectWebSocket, reconnectInterval);
    };
    
    ws.onerror = function(error) {
        console.error('WebSocket错误:', error);
    };
}

// 发送消息
function sendMessage(content) {
    if (ws && ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify({
            type: 'chat',
            content: content
        }));
    }
}

// 页面加载完成后连接WebSocket
layui.use(['layer'], function() {
    connectWebSocket();
});
```

## 配置模板

### settings.py配置
```python
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

DEBUG = os.getenv("DEBUG", "true").lower() == "true"

SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-change-in-production")

PORT = int(os.getenv("PORT", 10010))

DATABASE_PATH = BASE_DIR / "database" / "finderos.db"

TEMPLATE_PATH = BASE_DIR / "app" / "templates"
STATIC_PATH = BASE_DIR / "app" / "static"

LOGIN_URL = "/"
ADMIN_LOGIN_URL = "/admin"

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o")

SESSION_COOKIE_NAME = "datafinder_session"
SESSION_EXPIRES_DAYS = 7

MAX_CONTENT_LENGTH = 50 * 1024 * 1024

ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "*").split(",")
```

### security.py配置
```python
OWASP_TOP_10 = {
    "A01_2021": {"name": "Broken Access Control", "mitigations": [...]},
    "A02_2021": {"name": "Cryptographic Failures", "mitigations": [...]},
    # ... 其他OWASP风险
}

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "X-XSS-Protection": "1; mode=block",
    "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
    "Content-Security-Policy": "default-src 'self'",
    "Referrer-Policy": "strict-origin-when-cross-origin"
}

RATE_LIMIT_CONFIG = {
    "login_attempts": {"limit": 5, "window_seconds": 300},
    "api_requests": {"limit": 100, "window_seconds": 60}
}
```

### app.py配置
```python
from config.settings import *

settings = dict(
    template_path=str(TEMPLATE_PATH),
    static_path=str(STATIC_PATH),
    cookie_secret=SECRET_KEY,
    login_url=LOGIN_URL,
    xsrf_cookies=True,
    debug=DEBUG,
    autoreload=True
)
```

## 响应式设计模板

### 响应式栅格布局
```html
<div class="layui-container">
    <div class="layui-row">
        <!-- 大屏幕：3列，中等屏幕：2列，小屏幕：1列 -->
        <div class="layui-col-md4 layui-col-sm6 layui-col-xs12">
            <div class="card">内容1</div>
        </div>
        <div class="layui-col-md4 layui-col-sm6 layui-col-xs12">
            <div class="card">内容2</div>
        </div>
        <div class="layui-col-md4 layui-col-sm6 layui-col-xs12">
            <div class="card">内容3</div>
        </div>
    </div>
</div>
```

### 媒体查询CSS
```css
/* 超小屏幕（手机） */
@media screen and (max-width: 768px) {
    .container {
        padding: 10px;
    }
    .sidebar {
        display: none;
    }
}

/* 小屏幕（平板） */
@media screen and (min-width: 769px) and (max-width: 992px) {
    .container {
        padding: 15px;
    }
}

/* 中等屏幕（笔记本） */
@media screen and (min-width: 993px) and (max-width: 1200px) {
    .container {
        padding: 20px;
    }
}

/* 大屏幕（桌面） */
@media screen and (min-width: 1201px) {
    .container {
        padding: 30px;
    }
}
```

### 沉浸式风格CSS
```css
/* 深色主题 */
.dark-theme {
    background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
    color: #ffffff;
}

/* 玻璃拟态效果 */
.glass-card {
    background: rgba(255, 255, 255, 0.1);
    backdrop-filter: blur(10px);
    border: 1px solid rgba(255, 255, 255, 0.2);
    border-radius: 16px;
}

/* 渐变按钮 */
.gradient-btn {
    background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
    border: none;
    color: white;
    padding: 12px 24px;
    border-radius: 8px;
    cursor: pointer;
    transition: transform 0.3s ease;
}

.gradient-btn:hover {
    transform: translateY(-2px);
}
```

## 路由模板

### 路由定义格式
```python
return tornado.web.Application([
    (r"/path", HandlerClass),
], **settings)
```

### 当前路由表

#### 用户侧-前台路由 (http://xxx/)
| 路径 | 处理器 | 描述 |
|------|--------|------|
| `/` | LoginHandler | 用户登录页面 |
| `/logout` | LogoutHandler | 用户登出操作 |
| `/index` | IndexHandler | 用户首页（智能对话） |
| `/ws` | WebSocketHandler | WebSocket实时通信 |

#### 管理侧-后台路由 (http://xxx/admin/)
| 路径 | 处理器 | 描述 |
|------|--------|------|
| `/admin` | AdminLoginHandler | 后台登录页面 |
| `/admin/logout` | AdminLogoutHandler | 后台登出操作 |
| `/admin/index` | AdminIndexHandler | 后台首页 |
| `/admin/users` | AdminUserHandler | 用户管理 |
| `/admin/roles` | AdminRoleHandler | 角色管理 |
| `/admin/menus` | AdminMenuHandler | 菜单管理 |
| `/admin/data` | AdminDataHandler | 数据管理 |
| `/admin/crawler` | AdminCrawlerHandler | 采集管理 |
| `/admin/agent` | AdminAgentHandler | 数字员工 |
| `/admin/model` | AdminModelHandler | 模型引擎 |
| `/admin/dashboard` | AdminDashboardHandler | 数智大屏 |
| `/admin/opinion` | AdminOpinionHandler | 舆情大屏 |

### 路由设计原则
1. **前后台分离**: 用户侧使用根路径，后台使用`/admin/`前缀
2. **RESTful风格**: 使用名词复数形式（users, roles, menus）
3. **统一命名**: 处理器命名遵循`{Module}{Action}Handler`格式
4. **权限控制**: 后台路由使用`tornado.web.authenticated`装饰器
5. **WebSocket独立**: `/ws`作为实时通信端点

## 数据库表模板

### users表结构
```sql
CREATE TABLE users(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    salt TEXT NOT NULL,
    role_id INTEGER DEFAULT 2,
    status INTEGER DEFAULT 1,
    create_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
    update_at TEXT DEFAULT (datetime('now','localtime'))
)
```

### roles表结构
```sql
CREATE TABLE roles(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    description TEXT,
    permissions TEXT,
    create_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
    update_at TEXT DEFAULT (datetime('now','localtime'))
)
```

### chat_history表结构
```sql
CREATE TABLE chat_history(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    message TEXT NOT NULL,
    response TEXT,
    message_type TEXT DEFAULT 'user',
    model_name TEXT,
    create_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
    FOREIGN KEY (user_id) REFERENCES users(id)
)
```

### menus表结构
```sql
CREATE TABLE menus(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    url TEXT,
    parent_id INTEGER DEFAULT 0,
    icon TEXT,
    sort_order INTEGER DEFAULT 0,
    status INTEGER DEFAULT 1,
    create_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
)
```

## 测试模板

### 测试文件结构
```python
import os
import sys

project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from app.models.db import init_db
# 导入需要测试的模型

init_db()
# 编写测试逻辑
```