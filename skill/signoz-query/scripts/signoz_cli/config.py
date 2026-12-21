"""安装副本的多环境配置、摘要和原子更新。"""

import json
import os
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

from .errors import CliError
from .paths import SKILL_ROOT


class ConfigStore:
    """从当前安装副本的 config/config.json 读取和更新认证信息；SIGNOZ_QUERY_CONFIG 可改用其他文件。"""

    EXAMPLE_URL = "https://signoz.example.invalid"
    EXAMPLE_API_KEY = "replace-with-your-api-key"

    def __init__(self, root=SKILL_ROOT):
        override = os.environ.get("SIGNOZ_QUERY_CONFIG")
        # 多个安装副本共用一份凭据，或安装目录只读时，用环境变量指向外部配置文件。
        self.path = Path(override).expanduser() if override else root / "config/config.json"

    @classmethod
    def example(cls):
        """返回发布包使用的假配置，不包含本机环境或凭据。"""
        return {"schemaVersion": 1, "environments": {"example": {
            "url": cls.EXAMPLE_URL, "apiKey": cls.EXAMPLE_API_KEY}}}

    def read(self):
        if not self.path.exists():
            return {"schemaVersion": 1, "environments": {}}
        try:
            data = json.loads(self.path.read_text(encoding="utf-8-sig"))
            if data.get("schemaVersion") != 1 or not isinstance(data.get("environments"), dict):
                raise ValueError()
            if not all(isinstance(v, dict) for v in data["environments"].values()):
                raise ValueError()
            return data
        except (ValueError, AttributeError) as exc:
            raise CliError("CONFIG_INVALID", "配置文件损坏，请确认恢复方式", path=str(self.path)) from exc

    @staticmethod
    def summary(name, entry):
        has_url = bool(entry.get("url") and entry["url"] != ConfigStore.EXAMPLE_URL)
        has_key = bool(entry.get("apiKey") and entry["apiKey"] != ConfigStore.EXAMPLE_API_KEY)
        return {"name": name, "url": entry.get("url", ""), "hasApiKey": has_key,
                "complete": has_url and has_key}

    def list(self):
        return [self.summary(name, entry) for name, entry in self.read()["environments"].items()]

    def settings(self):
        """可选的全局设置：默认环境、环境别名、超时与调用日志；没有时返回空值。"""
        data = self.read()
        aliases = data.get("aliases") or {}
        default = data.get("defaultEnvironment")
        timeout = data.get("timeoutSeconds")
        if not isinstance(aliases, dict) or not all(isinstance(v, str) for v in aliases.values()):
            raise CliError("CONFIG_INVALID", "aliases 需要“别名: 环境名”对象", path=str(self.path))
        if default is not None and not isinstance(default, str):
            raise CliError("CONFIG_INVALID", "defaultEnvironment 需要环境名字符串", path=str(self.path))
        if timeout is not None and (isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or timeout <= 0):
            raise CliError("CONFIG_INVALID", "timeoutSeconds 需要正数", path=str(self.path))
        call_log = data.get("callLog")
        return {"defaultEnvironment": default, "aliases": aliases, "timeoutSeconds": timeout,
                "callLog": str(Path(call_log).expanduser()) if isinstance(call_log, str) and call_log else None}

    def local_notes(self):
        """与配置文件同目录的 notes.md：本安装的环境说明（服务命名、数据量提示等），不随包分发。"""
        path = self.path.with_name("notes.md")
        return path.read_text(encoding="utf-8-sig").strip() if path.is_file() else ""

    def resolve(self, name):
        """把别名换成实际环境名；未指定时用 defaultEnvironment。"""
        settings = self.settings()
        name = name or settings["defaultEnvironment"]
        return settings["aliases"].get(name, name) if name else name

    def select(self, name=None):
        environments = self.read()["environments"]
        if not environments:
            raise CliError("CONFIG_REQUIRED", "请提供环境名称、URL 和 API Key", path=str(self.path))
        name = self.resolve(name)
        if not name:
            environments = {key: entry for key, entry in environments.items()
                            if entry != self.example()["environments"]["example"]}
            if not environments:
                raise CliError("CONFIG_REQUIRED", "请将示例替换为实际环境的 URL 和 API Key", path=str(self.path))
            if len(environments) != 1:
                raise CliError("ENVIRONMENT_REQUIRED", "请选择本次查询环境", environments=list(environments))
            name = next(iter(environments))
        entry = environments.get(name, {})
        missing = [key for key, example in (("url", self.EXAMPLE_URL), ("apiKey", self.EXAMPLE_API_KEY))
                   if not entry.get(key) or entry[key] == example]
        if missing:
            raise CliError("CONFIG_REQUIRED", "指定环境缺少配置", environment=name, missing=missing)
        self.validate(entry)
        timeout = self.settings()["timeoutSeconds"]
        return name, {**entry, **({"timeoutSeconds": timeout} if timeout else {})}

    @staticmethod
    def validate(entry):
        address = entry.get("url")
        if not isinstance(address, str):
            raise CliError("INVALID_ARGUMENT", "url 需要 http(s) 地址字符串")
        try:
            url = urlsplit(address)
        except ValueError as exc:
            raise CliError("INVALID_ARGUMENT", "URL 地址格式不正确") from exc
        if url.scheme not in ("https", "http") or not url.netloc or url.username or url.password or url.query or url.fragment:
            raise CliError("INVALID_ARGUMENT", "URL 需要 http(s) 地址，可带路径前缀，不能含凭据、查询参数或片段")
        if not isinstance(entry.get("apiKey"), str) or not entry["apiKey"].strip():
            raise CliError("INVALID_ARGUMENT", "apiKey 需要非空字符串")

    def update(self, name, patch):
        """按名称合并并原子保存环境；仅有示例时，真实连接写入会一并移除示例。"""
        if not name or not isinstance(patch, dict) or not patch or set(patch) - {"url", "apiKey"}:
            raise CliError("INVALID_ARGUMENT", "配置输入只能包含 url、apiKey，且需要环境名称")
        data = self.read()
        entry = {**data["environments"].get(name, {}), **patch}
        self.validate(entry)
        entry["url"] = entry["url"].rstrip("/")
        if data["environments"] == self.example()["environments"] and self.summary(name, entry)["complete"]:
            data["environments"].clear()
        data["environments"][name] = entry
        # 配置文件是软链时写入其指向的文件，保留软链。
        target = self.path.resolve() if self.path.is_symlink() else self.path
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n", dir=target.parent,
                                             prefix=".config-", suffix=".tmp", delete=False) as stream:
                temporary = stream.name
                json.dump(data, stream, ensure_ascii=False, indent=2)
                stream.write("\n")
            os.chmod(temporary, 0o600)
            os.replace(temporary, target)
        finally:
            if temporary and os.path.exists(temporary):
                os.unlink(temporary)
        return self.summary(name, entry)
