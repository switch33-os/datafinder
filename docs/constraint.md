# 开发约束与要求

## 技术约束

### Python版本
- 使用Python 3.11版本
- 所有代码必须兼容Python 3.11语法

### 框架要求
- 必须使用Tornado Web Framework进行开发
- 不得随意引入其他Web框架

### 数据库要求
- 使用SQLite3作为数据库
- 数据库文件存储在`database/finderos.db`
- 数据库操作必须使用参数化查询，防止SQL注入

### 编码规范
- 使用UTF-8编码
- 缩进统一为4个空格
- 变量命名采用snake_case风格
- 类命名采用PascalCase风格

## 安全约束

### OWASP Top 10 安全策略

#### A01: Broken Access Control (访问控制被破坏)
- 实现基于角色的访问控制(RBAC)
- 验证用户角色和权限
- 限制API访问频率
- 实现会话超时机制
- 禁止直接URL访问未授权资源

#### A02: Cryptographic Failures (密码学失败)
- 使用PBKDF2_HMAC算法进行密码哈希
- 为每个用户生成独立随机salt(16字节)
- 禁止明文存储敏感数据
- 使用安全Cookie(Secure, HttpOnly, SameSite)

#### A03: Injection (注入攻击)
- 所有数据库操作使用参数化查询
- 使用SQLite3的?占位符
- 用户输入长度限制和特殊字符过滤
- 禁止字符串拼接SQL

#### A04: Insecure Design (不安全的设计)
- 采用MVC分层架构
- 分离关注点，权限分离
- 输入验证层和错误处理策略

#### A05: Security Misconfiguration (安全配置错误)
- DEBUG=False(生产环境)
- 配置文件分离开发/生产环境
- 限制错误信息暴露
- 移除默认管理员账户

#### A06: Vulnerable and Outdated Components (过时组件)
- 使用venv隔离依赖
- 定期更新依赖版本
- 保持Tornado最新版本

#### A07: Authentication/Session Management (身份验证失败)
- 安全Cookie会话管理
- 登录失败次数限制
- 会话超时设置
- 密码复杂度要求

#### A08: Software and Data Integrity (数据完整性失败)
- 敏感配置使用环境变量
- 配置文件权限限制
- 禁止运行时修改配置

#### A09: Security Logging and Monitoring (日志监控失败)
- 请求日志记录
- 异常和错误日志
- 安全事件记录
- 日志文件权限保护

#### A10: SSRF (服务端请求伪造)
- URL参数验证
- 禁止访问内网IP
- 协议白名单(http/https)
- DNS解析验证

### 安全响应头
```
X-Content-Type-Options: nosniff
X-Frame-Options: DENY
X-XSS-Protection: 1; mode=block
Strict-Transport-Security: max-age=31536000; includeSubDomains
Content-Security-Policy: default-src 'self'
Referrer-Policy: strict-origin-when-cross-origin
```

### 密码安全
- 必须使用PBKDF2_HMAC算法进行密码哈希
- 必须为每个用户生成独立的随机salt（至少16字节）
- 迭代次数至少为100000次
- 禁止明文存储密码

### Cookie安全
- 使用Tornado的`set_secure_cookie`设置会话Cookie
- 必须配置`cookie_secret`
- 启用`xsrf_cookies=True`防止跨站请求伪造

### 输入验证
- 所有用户输入必须进行验证
- 用户名和密码不能为空
- 禁止使用危险字符

## 架构约束

### 系统分层约束

#### 用户侧-前台
- 模板文件必须放在 `app/templates/` 根目录下
- 面向普通用户，提供Chat模式智能对话功能
- 包含：用户登录、用户注册、智能对话、数字员工、天气、新闻等功能

#### 管理侧-后台
- 模板文件必须放在 `app/templates/admin/` 目录下
- 面向管理员，提供系统管理功能
- 包含：用户管理、角色管理、功能管理、菜单管理、数据管理等功能

### UI框架约束

#### Layui优先原则
- 系统后台和用户前台侧的界面必须优先使用Layui组件
- Layui组件包路径: `app/static/dist/layui/`
- 官方文档: https://layui.dev/docs/2/

#### Bootstrap补充原则
- Bootstrap仅用于补充样式或特殊界面需求
- Bootstrap组件包路径: `app/static/dist/bootstrap-5.3.8-dist/`

### WebSocket约束
- 使用Tornado内置WebSocket支持
- WebSocket连接需要验证用户登录状态
- 消息格式采用JSON格式
- 实现心跳机制保持连接活跃

### OpenAI API约束
- 使用openai SDK进行大模型通信
- API Key必须通过环境变量配置
- 支持流式响应以实现实时对话体验
- 对话历史需要进行合理管理和截断

### MVC模式
- 严格遵循MVC架构
- 数据访问逻辑必须放在Model层
- 业务逻辑和请求处理放在Controller层
- 展示逻辑放在View层

### 文件结构
- 新增控制器必须放在`app/controllers/`目录
- 新增模型必须放在`app/models/`目录
- 用户侧模板必须放在`app/templates/`目录
- 后台管理模板必须放在`app/templates/admin/`目录
- 静态资源必须放在`app/static/`目录
- 配置文件必须放在`config/`目录

### 配置文件约束
- 所有配置存放在`config/`目录下
- 配置文件分为：settings.py(基础配置)、security.py(安全配置)
- 敏感配置必须通过环境变量配置(OPENAI_API_KEY, SECRET_KEY等)
- 禁止在代码中硬编码敏感信息
- 配置文件权限限制，仅允许管理员访问

### 角色权限约束
- 系统预设两种角色：管理员（role_id=1）、普通用户（role_id=2）
- 用户注册默认分配普通用户角色
- 后台管理功能仅管理员可访问
- 权限验证通过Controller层实现

## 开发规范

### 虚拟环境
- 所有开发必须在venv虚拟环境中进行
- 启动命令: `venv\Scripts\activate`（Windows）

### 代码修改
- 修改代码前必须阅读相关文件的最新内容
- 保持代码风格与现有代码一致
- 避免引入不必要的依赖

### 测试要求
- 新增功能必须编写测试用例
- 测试文件放在`test/`目录
- 测试前必须初始化数据库