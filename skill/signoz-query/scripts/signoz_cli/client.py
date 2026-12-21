"""保留基础路径的 SigNoz HTTP 客户端，仅暴露已选查询接口。"""

import httpx

from .errors import CliError
from .proxy_env import normalized_proxy_env


class SigNozClient:
    """共享认证、有限超时与上游错误归类，不自动重试查询。"""

    DEFAULT_TIMEOUT = 60

    def __init__(self, config):
        self.key = config["apiKey"]
        self.url = config["url"].rstrip("/")
        with normalized_proxy_env():
            self.http = httpx.Client(headers={"SIGNOZ-API-KEY": self.key, "Accept": "application/json"},
                                     timeout=httpx.Timeout(config.get("timeoutSeconds") or self.DEFAULT_TIMEOUT, connect=10), follow_redirects=False)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.http.close()

    def request(self, method, path, **kwargs):
        try:
            response = self.http.request(method, self.url + path, **kwargs)
        except httpx.RequestError as exc:
            raise CliError("NETWORK_ERROR", "无法连接所选 SigNoz 环境", reason=type(exc).__name__) from exc
        try:
            payload = response.json()
        except ValueError:
            payload = None
        if response.is_error or response.is_redirect or (isinstance(payload, dict) and payload.get("status") == "error"):
            code = {401: "AUTHENTICATION_FAILED", 403: "PERMISSION_DENIED",
                    404: "UNSUPPORTED_FEATURE", 405: "UNSUPPORTED_FEATURE"}.get(response.status_code, "UPSTREAM_ERROR")
            message = "SigNoz 请求失败"
            if isinstance(payload, dict):
                message = payload.get("message") or payload.get("error") or message
            message = str(message).replace(self.key, "[REDACTED]")[:2000]
            raise CliError(code, message, httpStatus=response.status_code, endpoint=path)
        if payload is None:
            raise CliError("UPSTREAM_ERROR", "SigNoz 返回了非 JSON 响应", endpoint=path)
        return payload
