# 项目需求与跟踪

## 当前已实现功能

### UI框架
| 功能 | 状态 | 描述 |
|------|------|------|
| Layui组件包 | 已完成 | 已本地化到 `app/static/dist/layui/` |
| Bootstrap组件包 | 已完成 | 已本地化到 `app/static/dist/bootstrap-5.3.8-dist/` |

### 用户认证模块
| 功能 | 状态 | 描述 |
|------|------|------|
| 用户登录 | 已完成 | 用户输入用户名密码进行身份验证 |
| 用户登出 | 已完成 | 清除会话Cookie，返回登录页 |
| 用户注册 | 已完成 | 前端注册页 + RegisterHandler + UserRepository |
| 密码加密存储 | 已完成 | 使用PBKDF2_HMAC + salt |
| 安全Cookie会话 | 已完成 | 使用Tornado secure cookie |
| XSRF保护 | 已完成 | 启用xsrf_cookies |

### 权限管理模块（RBAC）
| 功能 | 状态 | 描述 |
|------|------|------|
| 用户管理 | 已完成 | 列表/搜索/新增/删除/修改/禁用，分页20条/页 |
| 角色管理 | 已完成 | 系统默认角色，CRUD，功能树联动分配权限 |
| 功能管理 | 已完成 | 一级+二级功能，图标/名称/路由，启用/禁用 |
| 菜单管理 | 已完成 | 同步functions表，排序管理，可见性切换，菜单预览 |
| 数据库表 | 已完成 | users/roles/functions/role_functions/menus 5表 |

### 页面展示
| 功能 | 状态 | 描述 |
|------|------|------|
| 登录页面 | 已完成 | 现代化双栏布局登录页，左侧品牌展示+右侧表单 |
| 注册页面 | 已完成 | 与后台用户管理字段一致（用户名+密码+确认密码） |
| 用户首页 | 已完成 | ChatGPT风格沉浸式对话界面，左栏LOGO+模型选择+任务列表，右栏对话区+输入区 |
| 后台管理首页 | 已完成 | 统计卡片 + 最近操作时间线 |
| 用户管理页 | 已完成 | Layui数据表格 + 搜索 + 弹窗CRUD |
| 角色管理页 | 已完成 | 表格 + Layui树形功能分配 |
| 功能管理页 | 已完成 | 一级+二级功能CRUD |
| 菜单管理页 | 已完成 | 菜单树预览 + 排序/可见性管理 |
| 基础模板 | 已完成 | 统一的HTML基础结构 |

### 用户侧对话系统
| 功能 | 状态 | 描述 |
|------|------|------|
| 用户主页布局 | 已完成 | 左右布局自适应：A区LOGO+标题 / B区模型下拉选择 / C区任务历史 / D区聊天气泡 / E区输入区 |
| 聊天气泡 | 已完成 | 左AI右用户气泡风格，支持流式SSE打字机效果 |
| 模型选择联动 | 已完成 | 下拉选择后台模型引擎中的模型，默认选中默认模型 |
| 对话历史 | 已完成 | localStorage持久化，自动生成标题，点击切换历史记录 |
| 快捷命令 / | 已完成 | 输入/唤出快捷功能菜单（新对话/项目计划/文案等） |
| @数字员工 | 已完成 | 输入@唤出数字员工列表，@xxx 与数字员工对话 |
| 数字员工优先调度 | 已完成 | @Agent优先使用Agent配置的模型，无模型时使用系统默认模型 |

### 后台管理其他页面
| 功能 | 状态 | 描述 |
|------|------|------|
| 数据管理 | 页面完成 | 数据列表展示（后端待开发） |
| 采集管理 | 页面完成 | 采集任务列表（后端待开发） |
| 数字员工 | 已完成 | Agent配置列表+CRUD+执行引擎+前端测试 |
| 模型引擎 | 已完成 | 模型接入列表+CRUD+SSE流式对话 |
| 数智大屏 | 页面完成 | 数据大屏展示（后端待开发） |
| 舆情大屏 | 页面完成 | 舆情监控大屏（后端待开发） |

### 数据库
| 功能 | 状态 | 描述 |
|------|------|------|
| users表 | 已完成 | id, username, password_hash, salt, role_id, status, create_at |
| roles表 | 已完成 | id, name, description, is_system, create_at |
| functions表 | 已完成 | id, name, icon, route, parent_id, sort_order, status, create_at |
| role_functions表 | 已完成 | id, role_id, function_id (UNIQUE) |
| menus表 | 已完成 | id, name, function_id, parent_id, sort_order, icon, route, visible, create_at |
| 默认数据初始化 | 已完成 | 普通用户/系统管理员角色，admin账户，百度新闻瞭望源，采集专员Agent |
| deep_collection_tasks表 | 已完成 | 深度采集任务持久化表 |

### WebSocket模块
| 功能 | 状态 | 描述 |
|------|------|------|
| WebSocket连接 | 已完成 | 基础连接框架 |
| 消息路由 | 框架完成 | chat/weather/news/music/movie/agent类型 |

### 深度采集模块
| 功能 | 状态 | 描述 |
|------|------|------|
| 深度采集引擎 | 已完成 | 6步标准流程：初始化→获取数据源→调度采集专员→网页抓取→AI解析→保存结果 |
| 深度采集悬浮面板 | 已完成 | 实时状态/进度条/步骤列表/执行日志/采集结果展示 |
| 已采集数据查看 | 已完成 | 对已深度采集的数据项点击查看采集详情 |
| 批量深度采集 | 已完成 | 多选数据项后批量执行深度采集 |
| 更新采集 | 已完成 | 对已采集的数据项重新执行采集 |
| deep_collection_tasks表 | 已完成 | 任务ID/状态/进度/步骤/日志/结果/Agent信息 |

### Bug修复
| 问题 | 修复结果 |
|------|---------|
| XSRF导致所有AJAX POST请求403 | 在base.html添加全局AJAX XSRF令牌自动附加 |
| 数字员工表单无法创建/编辑 | 修复$(idx)选择器错误为$(layero)；添加lay-filter="agentType"使类型切换生效 |
| 瞭望源管理表单无法创建/编辑 | 修复$(idx)选择器错误为$(layero) |
| 模型引擎表单无法创建/编辑 | 修复$(idx)选择器错误为$(layero) |

### 默认数据种子
| 数据 | 说明 |
|------|------|
| 采集专员(collector) | LLM型数字员工，专门用于深度采集的AI智能分析 |

## 待实现功能

### 后续规划
| 功能 | 优先级 | 描述 |
|------|--------|------|
| 数据管理后端 | 中 | data_list.html后端CRUD |
| 采集管理后端 | 中 | crawler_list.html后端定时任务 |
| 大屏数据对接 | 低 | dashboard/opinion 真实数据 |
| WebSocket增强 | 低 | 深度采集任务实时推送 |

## API 路由表

### 后台管理 API
| 方法 | 路由 | 说明 |
|------|------|------|
| GET | /admin/api/users | 用户列表（?page=1&page_size=20&keyword=） |
| POST | /admin/api/users | 新增用户 |
| PUT | /admin/api/users/{id} | 修改用户 |
| DELETE | /admin/api/users/{id} | 删除用户 |
| PATCH | /admin/api/users/{id} | 切换启用/禁用 |
| GET | /admin/api/roles | 角色列表 |
| POST | /admin/api/roles | 新增角色 |
| PUT | /admin/api/roles/{id} | 修改角色 |
| DELETE | /admin/api/roles/{id} | 删除角色 |
| GET | /admin/api/roles/{id}/functions | 获取角色功能权限 |
| PUT | /admin/api/roles/{id}/functions | 设置角色功能权限 |
| GET | /admin/api/functions | 功能列表+树 |
| POST | /admin/api/functions | 新增功能 |
| PUT | /admin/api/functions/{id} | 修改功能 |
| DELETE | /admin/api/functions/{id} | 删除功能 |
| PATCH | /admin/api/functions/{id} | 切换启用/禁用 |
| GET | /admin/api/menus | 菜单树 |
| POST | /admin/api/menus | 从functions同步菜单 |
| PUT | /admin/api/menus/{id} | 更新菜单排序 |
| PATCH | /admin/api/menus/{id} | 切换可见性 |
| POST | /admin/api/watch/search | 瞭望采集执行搜索 |
| POST | /admin/api/watch/test | 测试瞭望源 |
| GET | /admin/api/watch_sources | 瞭望源列表 |
| POST | /admin/api/watch_sources | 新增瞭望源 |
| PUT | /admin/api/watch_sources/{id} | 修改瞭望源 |
| DELETE | /admin/api/watch_sources/{id} | 删除瞭望源 |
| GET | /admin/api/warehouse | 数据仓库列表 |
| POST | /admin/api/warehouse/save | 从瞭望采集保存到仓库 |
| GET/PUT/DELETE | /admin/api/warehouse/{id} | 仓库项操作 |
| POST | /admin/api/warehouse/deep-collect | 深度采集（单条） |
| POST | /admin/api/warehouse/deep-collect/batch | 深度采集（批量） |
| GET | /admin/api/warehouse/deep-collect/task/{id} | 获取任务状态 |
| GET | /admin/api/warehouse/deep-collect/result/{id} | 获取采集结果 |
| GET | /admin/api/warehouse/deep-collect/tasks/{id} | 数据项的所有任务 |
| GET/POST | /admin/api/models | 模型引擎列表/新增 |
| PUT/DELETE | /admin/api/models/{id} | 修改/删除模型引擎 |
| POST | /admin/api/models/chat | SSE流式对话 |
| GET/POST | /admin/api/agents | 数字员工列表/新增 |
| PUT/DELETE | /admin/api/agents/{id} | 修改/删除数字员工 |
| POST | /admin/api/agents/execute | 执行数字员工 |
| GET | /admin/warehouse | 数据仓库页面 |
| GET | /admin/crawler | 采集管理页面 |
| GET | /admin/agent | 数字员工页面 |
| GET | /admin/model | 模型引擎页面 |

## 测试用例覆盖
| 测试场景 | 状态 | 文件 |
|----------|------|------|
| 用户创建 | 已覆盖 | test/test_user_models.py |
| 用户验证（正确密码） | 已覆盖 | test/test_user_models.py |
| 用户验证（错误密码） | 已覆盖 | test/test_user_models.py |
| 用户验证（不存在用户） | 已覆盖 | test/test_user_models.py |
| 深度采集执行 | 已验证 | 深度采集引擎完成全部6步骤 |
| 采集专员Agent | 已验证 | collector Agent可被深度采集引擎调度 |
| 批量深度采集 | 已验证 | DeepCollectBatchApiHandler 支持多ID批量 |
