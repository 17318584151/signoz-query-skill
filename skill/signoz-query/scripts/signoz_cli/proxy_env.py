"""规范化 NO_PROXY 中 httpx 无法解析的方括号 IPv6 条目。

部分容器与 Agent 沙箱会在 NO_PROXY/no_proxy 中写入 [::1] 这类方括号
IPv6 条目。httpx 读取代理环境变量时把每项当作 URL 模式解析，方括号
写法会触发 InvalidURL，导致所有联网命令失败。把这类条目改写为等价的
all://[::1]（可带端口）形式后，httpx 能正确解析，代理绕过语义不变。
"""

import ipaddress
import os
import re
from contextlib import contextmanager

_BRACKETED_IPV6 = re.compile(r"^(?:\*\.)?\[(?P<host>[^\]]+)\](?P<port>:\d+)?$")


def _normalize_entry(entry):
    match = _BRACKETED_IPV6.match(entry)
    if not match:
        return entry
    host = match.group("host")
    try:
        ipaddress.IPv6Address(host)
    except ValueError:
        return entry
    return "all://[%s]%s" % (host, match.group("port") or "")


def normalize_no_proxy(value):
    """返回规范化后的 NO_PROXY 值；无方括号 IPv6 条目时原样返回。"""
    entries = [entry.strip() for entry in value.split(",")]
    normalized = [_normalize_entry(entry) for entry in entries if entry]
    result = ",".join(normalized)
    return result if result != value else value


@contextmanager
def normalized_proxy_env():
    """在创建 httpx 客户端期间临时规范化 NO_PROXY，退出后恢复原值。

    httpx 在构造 Client 时读取代理环境变量并固化为 mounts，因此只需在
    构造期间改写当前进程的环境变量，不影响父进程与系统配置。
    """
    originals = {}
    for name in ("NO_PROXY", "no_proxy"):
        if name in os.environ:
            normalized = normalize_no_proxy(os.environ[name])
            if normalized != os.environ[name]:
                originals[name] = os.environ[name]
                os.environ[name] = normalized
    try:
        yield
    finally:
        os.environ.update(originals)
