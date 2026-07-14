OWASP_TOP_10 = {
    "A01_2021": {
        "name": "Broken Access Control",
        "description": "访问控制被破坏",
        "mitigations": [
            "实现基于角色的访问控制(RBAC)",
            "验证用户角色和权限",
            "限制API访问频率",
            "实现会话超时机制",
            "禁止直接URL访问未授权资源"
        ],
        "implementation": [
            "在BaseHandler中实现权限装饰器",
            "使用role_id字段区分管理员和普通用户",
            "后台管理路由检查管理员权限",
            "实现CSRF保护",
            "使用安全Cookie"
        ]
    },
    "A02_2021": {
        "name": "Cryptographic Failures",
        "description": "密码学失败",
        "mitigations": [
            "使用强密码哈希算法(PBKDF2_HMAC/SHA256)",
            "为每个用户生成独立随机salt",
            "禁止明文存储敏感数据",
            "使用HTTPS传输",
            "定期轮换密钥"
        ],
        "implementation": [
            "UserRepository中使用PBKDF2_HMAC加密",
            "secrets模块生成16字节salt",
            "100000次迭代",
            "Cookie设置secure标志(生产环境)",
            "设置SameSite属性"
        ]
    },
    "A03_2021": {
        "name": "Injection",
        "description": "注入攻击",
        "mitigations": [
            "使用参数化查询(Prepared Statements)",
            "验证和过滤所有用户输入",
            "使用ORM框架",
            "最小化数据库权限",
            "避免动态SQL"
        ],
        "implementation": [
            "所有数据库操作使用参数化查询",
            "SQLite3使用?占位符",
            "用户输入长度限制",
            "特殊字符过滤",
            "禁止字符串拼接SQL"
        ]
    },
    "A04_2021": {
        "name": "Insecure Design",
        "description": "不安全的设计",
        "mitigations": [
            "安全开发生命周期(SDLC)",
            "威胁建模",
            "安全需求分析",
            "安全设计模式",
            "最小权限原则"
        ],
        "implementation": [
            "分层架构(MVC)",
            "分离关注点",
            "权限分离",
            "输入验证层",
            "错误处理策略"
        ]
    },
    "A05_2021": {
        "name": "Security Misconfiguration",
        "description": "安全配置错误",
        "mitigations": [
            "安全默认配置",
            "禁用不必要的功能",
            "移除默认账户和密码",
            "定期更新和补丁",
            "禁用调试模式(生产环境)"
        ],
        "implementation": [
            "DEBUG=False(生产环境)",
            "配置文件分离开发/生产环境",
            "移除默认管理员账户",
            "限制错误信息暴露",
            "安全的cookie配置"
        ]
    },
    "A06_2021": {
        "name": "Vulnerable and Outdated Components",
        "description": "易受攻击的过时组件",
        "mitigations": [
            "定期更新依赖",
            "使用依赖管理工具",
            "移除未使用的依赖",
            "监控安全公告",
            "使用已知安全版本"
        ],
        "implementation": [
            "使用venv隔离依赖",
            "定期执行pip upgrade",
            "保持Tornado最新版本",
            "移除未使用的库",
            "安全审计依赖"
        ]
    },
    "A07_2021": {
        "name": "Authentication/Session Management Failures",
        "description": "身份验证/会话管理失败",
        "mitigations": [
            "强密码策略",
            "多因素认证(MFA)",
            "会话超时",
            "安全的会话存储",
            "防止会话固定"
        ],
        "implementation": [
            "安全Cookie会话管理",
            "session超时设置",
            "登录失败次数限制",
            "密码复杂度要求",
            "登出时清除所有会话"
        ]
    },
    "A08_2021": {
        "name": "Software and Data Integrity Failures",
        "description": "软件和数据完整性失败",
        "mitigations": [
            "使用数字签名",
            "验证第三方库完整性",
            "防止未授权修改",
            "使用安全的更新机制",
            "配置文件完整性检查"
        ],
        "implementation": [
            "配置文件权限限制",
            "敏感配置使用环境变量",
            "禁止运行时修改配置",
            "日志完整性保护",
            "代码审查流程"
        ]
    },
    "A09_2021": {
        "name": "Security Logging and Monitoring Failures",
        "description": "安全日志和监控失败",
        "mitigations": [
            "全面日志记录",
            "定期日志审查",
            "异常检测",
            "安全事件响应",
            "日志访问控制"
        ],
        "implementation": [
            "请求日志记录",
            "异常和错误日志",
            "安全事件记录",
            "日志轮转",
            "日志文件权限保护"
        ]
    },
    "A10_2021": {
        "name": "Server-Side Request Forgery (SSRF)",
        "description": "服务端请求伪造",
        "mitigations": [
            "验证URL输入",
            "禁止访问内部资源",
            "使用白名单",
            "限制协议",
            "隔离服务器"
        ],
        "implementation": [
            "URL参数验证",
            "禁止访问内网IP",
            "协议白名单(http/https)",
            "DNS解析验证",
            "超时设置"
        ]
    }
}

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "X-XSS-Protection": "1; mode=block",
    "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
    "Content-Security-Policy": "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; object-src 'none'",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "geolocation=(), microphone=(), camera=()"
}

RATE_LIMIT_CONFIG = {
    "login_attempts": {"limit": 5, "window_seconds": 300},
    "api_requests": {"limit": 100, "window_seconds": 60},
    "websocket_messages": {"limit": 1000, "window_seconds": 60}
}