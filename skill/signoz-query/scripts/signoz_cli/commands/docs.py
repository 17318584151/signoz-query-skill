"""联网读取官方 Markdown，不使用业务环境或认证配置。"""

from datetime import datetime, timezone
from urllib.parse import urlsplit

import httpx

from ..documents import canonical_url, headings, slug
from ..errors import CliError
from ..output import result
from ..proxy_env import normalized_proxy_env


def execute(command, args):
    """获取官方文档全文或指定章节，保留来源和抓取时间。"""
    url = canonical_url(args["url"])
    source_url = url.rstrip("/") + ".md"
    try:
        with normalized_proxy_env():
            response = httpx.get(source_url, timeout=30, follow_redirects=True,
                                 headers={"Accept": "text/markdown"})
    except httpx.RequestError as exc:
        raise CliError("NETWORK_ERROR", "无法连接 SigNoz 官方文档", reason=type(exc).__name__,
                       url=source_url) from exc
    if response.status_code == 404:
        raise CliError("DOC_NOT_FOUND", "官方文档不存在，请通过网页搜索确认页面地址", url=url)
    if response.is_error:
        raise CliError("UPSTREAM_ERROR", "官方文档请求失败", httpStatus=response.status_code,
                       url=source_url)
    text = response.text
    if not text.strip() or text.lstrip().lower().startswith(("<!doctype html", "<html")):
        raise CliError("UPSTREAM_ERROR", "官方文档未返回 Markdown 正文", url=source_url)
    fetched_at = datetime.now(timezone.utc).isoformat()
    available = headings(text)
    title = next((item["text"] for item in available if item["level"] == 1), url.split("/")[-2])
    heading = args.get("heading") or urlsplit(args["url"]).fragment
    if heading:
        match = next((item for item in available if item["id"] == heading.lstrip("#")
                      or slug(item["text"]) == slug(heading.lstrip("# "))), None)
        if match is None:
            raise CliError("HEADING_NOT_FOUND", "文档中没有指定章节", available_headings=[
                {key: value for key, value in item.items() if key != "line"} for item in available])
        lines = text.splitlines(keepends=True)
        end = next((item["line"] for item in available if item["line"] > match["line"]
                    and item["level"] <= match["level"]), len(lines))
        text = "".join(lines[match["line"]:end])
    section = url.split("/docs/")[1].split("/")[0]
    return result(command, {"url": url, "title": title, "content": text,
                  "heading": heading, "section_slug": section,
                  "section_breadcrumb": section.replace("-", " "),
                  "available_headings": [{key: value for key, value in item.items() if key != "line"}
                                         for item in available],
                  "last_fetched_at": fetched_at, "truncation_reason": ""},
                  sourceUrl=str(response.url), fetchedAt=fetched_at)
