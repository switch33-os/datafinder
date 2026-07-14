import json
import re
import gzip
from io import BytesIO
import requests
from app.models.db import get_connection


class WatchSourceRepository:

    @staticmethod
    def get_list(page: int = 1, page_size: int = 20, keyword: str = ""):
        with get_connection() as conn:
            where, params = "", []
            if keyword:
                where = "WHERE name LIKE ?"
                params.append(f"%{keyword}%")
            total = conn.execute(f"SELECT COUNT(*) FROM watch_sources {where}", params).fetchone()[0]
            offset = (page - 1) * page_size
            rows = conn.execute(
                f"SELECT * FROM watch_sources {where} ORDER BY id DESC LIMIT ? OFFSET ?",
                params + [page_size, offset]
            ).fetchall()
            return [dict(r) for r in rows], total

    @staticmethod
    def get_all_enabled():
        with get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM watch_sources WHERE status = 1 ORDER BY id"
            ).fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def get_by_id(source_id: int):
        with get_connection() as conn:
            return conn.execute(
                "SELECT * FROM watch_sources WHERE id = ?", (source_id,)
            ).fetchone()

    @staticmethod
    def create(name: str, url_template: str, method: str = "GET",
               headers: str = "{}", description: str = "", status: int = 1) -> int:
        with get_connection() as conn:
            cur = conn.execute(
                "INSERT INTO watch_sources (name, url_template, method, headers, status, description) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (name, url_template, method, headers, status, description)
            )
            return cur.lastrowid

    @staticmethod
    def update(source_id: int, **kwargs) -> bool:
        allowed = ["name", "url_template", "method", "headers", "status", "description"]
        sets, params = [], []
        for k in allowed:
            if k in kwargs and kwargs[k] is not None:
                sets.append(f"{k} = ?")
                params.append(kwargs[k])
        if not sets:
            return False
        params.append(source_id)
        with get_connection() as conn:
            conn.execute(f"UPDATE watch_sources SET {', '.join(sets)} WHERE id = ?", params)
        return True

    @staticmethod
    def delete(source_id: int) -> bool:
        with get_connection() as conn:
            conn.execute("DELETE FROM watch_sources WHERE id = ?", (source_id,))
        return True


class WatchEngine:
    """瞭望采集引擎 — 模拟RequestHeaders发起请求，解析结果"""

    @staticmethod
    def search(source_id: int, keyword: str, page: int = 0) -> list:
        """对指定瞭望源执行采集，返回结果列表"""
        source = WatchSourceRepository.get_by_id(source_id)
        if not source:
            return []

        url = source["url_template"]
        # 替换模板变量
        url = url.replace("{keyword}", requests.utils.quote(keyword))
        url = url.replace("{pn}", str(page * 10))

        headers = {}
        try:
            headers = json.loads(source["headers"])
        except (json.JSONDecodeError, TypeError):
            pass

        method = source["method"].upper()

        try:
            if method == "GET":
                resp = requests.get(url, headers=headers, timeout=15)
            else:
                resp = requests.post(url, headers=headers, timeout=15)

            # 处理 gzip 编码
            if resp.headers.get("Content-Encoding") == "gzip":
                buf = BytesIO(resp.content)
                f = gzip.GzipFile(fileobj=buf)
                html = f.read().decode("utf-8", errors="ignore")
            else:
                html = resp.text

            return WatchEngine._parse_baidu_news(html)

        except requests.RequestException as e:
            return [{"title": f"请求失败: {str(e)}", "summary": "", "source": "", "url": "", "time": ""}]

    @staticmethod
    def _parse_baidu_news(html: str) -> list:
        """解析百度新闻搜索结果"""
        results = []
        # 匹配百度新闻结果卡片
        # 每个新闻项在 <div class="result-op"> 或类似结构中
        pattern = re.compile(
            r'<a[^>]*href="(https?://[^"]+)"[^>]*>\s*'  # URL
            r'(?:<[^>]*>)*\s*'                            # nested tags
            r'(.*?)'                                       # title
            r'</a>',
            re.DOTALL
        )

        # 更精确的百度新闻解析：找 h3 标签中的标题链接
        title_pattern = re.compile(
            r'<h3[^>]*class="[^"]*news-title[^"]*"[^>]*>.*?'
            r'<a[^>]*href="(https?://[^"]+)"[^>]*>(.*?)</a>',
            re.DOTALL | re.IGNORECASE
        )
        matches = title_pattern.findall(html)

        # 如果上面的 pattern 不匹配，尝试备用方案
        if not matches:
            # 备用：匹配所有带链接的新闻条目
            alt_pattern = re.compile(
                r'<a[^>]*href="(https?://www\.baidu\.com/link[^"]+)"[^>]*>'  # baidu redirect link
                r'(?:<[^>]*>)*'
                r'(.+?)'
                r'</a>',
                re.DOTALL
            )
            # 更通用的匹配
            matches = []
            # 找所有可能的标题
            blocks = re.findall(
                r'<div[^>]*class="[^"]*result[^"]*"[^>]*>(.*?)</div>\s*</div>',
                html, re.DOTALL
            )

        # 从 HTML 中提取摘要
        summary_pattern = re.compile(
            r'<span[^>]*class="[^"]*content[^"]*"[^>]*>(.*?)</span>',
            re.DOTALL
        )
        summaries = summary_pattern.findall(html)

        # 提取来源和时间
        info_pattern = re.compile(
            r'<span[^>]*class="[^"]*source[^"]*"[^>]*>(.*?)</span>',
            re.DOTALL
        )
        infos = info_pattern.findall(html)

        # 如果精确匹配失败，使用更简单的方式
        if not matches:
            # 直接找所有 h3 里的链接
            simple = re.findall(
                r'<h3[^>]*>.*?<a[^>]*href="(https?://[^"]+)"[^>]*>(.*?)</a>.*?</h3>',
                html, re.DOTALL
            )
            for i, (url, title) in enumerate(simple[:12]):
                title = re.sub(r'<[^>]+>', '', title).strip()
                results.append({
                    "title": title or "无标题",
                    "summary": (re.sub(r'<[^>]+>', '', summaries[i]) if i < len(summaries) else ""),
                    "source": "",
                    "url": url,
                    "time": ""
                })
            return results

        for i, (url, title) in enumerate(matches[:12]):
            title = re.sub(r'<[^>]+>', '', title).strip()
            results.append({
                "title": title or "无标题",
                "summary": (re.sub(r'<[^>]+>', '', summaries[i]) if i < len(summaries) else ""),
                "source": (re.sub(r'<[^>]+>', '', infos[i]) if i < len(infos) else ""),
                "url": url,
                "time": ""
            })

        return results

    @staticmethod
    def search_multi(source_ids: list, keyword: str, page: int = 0, source_pns: dict = None) -> dict:
        """多源采集，返回按源分组的结果。source_pns={source_id: pn_value}"""
        all_results = {}
        pns = source_pns or {}
        for sid in source_ids:
            source = WatchSourceRepository.get_by_id(sid)
            if source and source["status"] == 1:
                # 每个源使用独立的分页步长
                pn_val = int(pns.get(str(sid), page * 10))
                items = WatchEngine.search(sid, keyword, pn_val // 10)
                all_results[source["name"]] = items
        return all_results
