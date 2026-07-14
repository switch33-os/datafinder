import os
import sqlite3
from sqlite3 import Row  # 补上你漏写的 Row

def project_root():
    return os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir))

DB_PATH = os.path.join(project_root(), "database", "finderos.db")

def get_connection():
    # 获取数据库连接
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = Row  # 这里是点不是逗号
    return conn

def init_db():
    with get_connection() as conn:
        # 拼写错误：exeute → execute
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                salt TEXT NOT NULL,
                create_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
            )
        """)