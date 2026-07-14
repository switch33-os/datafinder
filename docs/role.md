# 项目角色与开发背景

## 项目概述
**项目名称**: datafinder（数据发现器）
**项目定位**: 政务智能管理与智能问数系统 - 一款Web B/S结构的数据智能采集和数据智能问数系统

## 系统架构
系统分为两个主要部分：

### 用户侧-前台
用户通过Chat模式与数据直接对话，实现智能问数。通过模型直接获得数据统计、分析、生成图形图像报表，是一个类似ChatGPT的智能应用。

### 管理侧-后台
系统管理和运维界面，包含用户管理、功能菜单管理、角色管理、数据管理等管理功能。

## 技术栈
- **语言**: Python 3.11
- **框架**: Tornado Web Framework
- **数据库**: SQLite3（轻量级嵌入式数据库）
- **模板引擎**: Tornado Templates
- **虚拟环境**: venv
- **实时通信**: WebSocket（Tornado内置支持）
- **大模型服务**: OpenAI API（用于AI对话功能）
- **UI框架**: Layui（优先）+ Bootstrap（补充）

### UI框架说明
- **Layui**: 系统后台和用户前台侧的界面优先使用Layui组件库
- **Bootstrap**: 用于补充样式或特殊界面需求
- 组件包已本地化，存放在 `app/static/dist/` 目录下

### UI设计要求
- **响应式设计**: 页面布局自适应不同屏幕尺寸
- **沉浸式风格**: 现代化UI设计，深色主题支持
- **自适应模式**: 同时支持移动端和PC端访问

### 响应式设计原则
- 使用Layui的响应式栅格系统(layui-container, layui-row, layui-col-*)
- 媒体查询适配不同设备尺寸
- 移动端优先设计思路
- 触控友好的交互元素

## 项目架构
采用经典的MVC（Model-View-Controller）架构模式：

### Model层（数据层）
- `app/models/db.py`: 数据库连接管理、表结构初始化
- `app/models/user.py`: 用户数据访问、密码加密验证
- `app/models/llm.py`: 大模型服务（待创建）
- `app/models/chat.py`: 对话历史管理（待创建）

### Controller层（控制层）
- `app/controllers/base.py`: 基础控制器，提供用户认证基类
- `app/controllers/auth.py`: 登录/登出控制器
- `app/controllers/home.py`: 用户首页控制器
- `app/controllers/admin.py`: 后台管理控制器（待创建）
- `app/controllers/websocket.py`: WebSocket控制器（待创建）

### View层（视图层）
#### 用户侧模板（templates/根目录）
- `base.html`: 用户侧基础模板
- `login.html`: 用户登录页面
- `register.html`: 用户注册页面（待创建）
- `index.html`: 用户首页（智能对话页面）

#### 管理侧模板（templates/admin/目录）
- `base.html`: 后台管理基础模板
- `index.html`: 后台管理首页（待创建）
- `login.html`: 后台登录页面（待创建）

## 安全特性
- 使用PBKDF2_HMAC算法进行密码哈希存储
- 使用secrets模块生成随机salt
- 使用Tornado安全Cookie进行会话管理
- 启用XSRF跨站请求伪造保护
- 实现OWASP Top 10安全策略
- 配置文件集中管理在`config/`目录
- 敏感配置通过环境变量注入

### OWASP Top 10安全策略
| 风险 | 策略 |
|------|------|
| A01: Broken Access Control | 基于角色的访问控制(RBAC) |
| A02: Cryptographic Failures | PBKDF2_HMAC密码加密 |
| A03: Injection | 参数化查询防SQL注入 |
| A04: Insecure Design | MVC分层架构 |
| A05: Security Misconfiguration | 安全默认配置 |
| A06: Vulnerable Components | 定期依赖更新 |
| A07: Authentication Failures | 安全会话管理 |
| A08: Data Integrity | 配置完整性保护 |
| A09: Logging Failures | 全面日志记录 |
| A10: SSRF | URL验证和白名单 |

## 配置管理
所有配置存放在`config/`目录下：
- `config/settings.py`: 基础配置（端口、路径、密钥等）
- `config/security.py`: 安全配置（OWASP策略、安全响应头等）
- 敏感配置通过环境变量配置，禁止硬编码

## 路由系统设计

### 用户侧-前台路由 (http://xxx/)
| 路由 | 处理器 | 描述 |
|------|--------|------|
| `/` | LoginHandler | 用户登录页面 |
| `/logout` | LogoutHandler | 用户登出操作 |
| `/index` | IndexHandler | 用户首页（智能对话） |
| `/ws` | WebSocketHandler | WebSocket实时通信 |

### 管理侧-后台路由 (http://xxx/admin/)
| 路由 | 处理器 | 描述 |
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

## 核心业务流程
### 用户侧流程
1. 用户访问首页 → 显示登录页
2. 用户输入用户名密码 → 验证身份 → 设置安全Cookie → 跳转到对话页面
3. 用户发送消息 → WebSocket转发 → 调用LLM → 流式返回结果
4. 用户点击退出 → 清除Cookie → 返回登录页

### 管理侧流程
1. 管理员访问 `/admin` → 显示后台登录页
2. 验证管理员身份 → 跳转到后台首页
3. 进行用户管理、角色管理、数据管理等操作

## 开发者角色
作为本项目的AI开发助手，负责：
- 理解项目架构和业务逻辑
- 按照要求完成代码开发和修改
- 维护提示词工程文件
- 确保代码质量和安全性