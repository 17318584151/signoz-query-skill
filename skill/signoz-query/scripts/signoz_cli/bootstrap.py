"""无需第三方依赖的自发现、诊断与统一异常出口。"""

import importlib.metadata
import json
import os
import sys
import time
import traceback
from datetime import datetime

from . import VERSION, METADATA_VERSION
from .errors import CliError
from .output import emit
from .paths import SKILL_ROOT

BUSINESS_GROUPS = ("logs", "traces", "fields", "services", "docs")


def doctor():
    dependencies = {}
    for name in ("click", "httpx"):
        try:
            dependencies[name] = {"installed": True, "version": importlib.metadata.version(name)}
        except importlib.metadata.PackageNotFoundError:
            dependencies[name] = {"installed": False}
    return {"python": {"executable": sys.executable, "version": sys.version.split()[0]},
            "dependencies": dependencies,
            "skillRoot": str(SKILL_ROOT), "ready": all(d["installed"] for d in dependencies.values())}


def run(argv):
    started = time.monotonic()
    code, error = _run(argv)
    _log_call(argv, code, error, time.monotonic() - started)
    return code


def _business_command(argv):
    """返回 (命令 ID, --env 值)；不是业务查询命令时命令 ID 为 None。"""
    environment, rest = None, list(argv)
    while rest and rest[0].startswith("--env"):
        if "=" in rest[0]:
            environment, rest = rest[0].split("=", 1)[1], rest[1:]
        else:
            environment, rest = (rest[1] if len(rest) > 1 else None), rest[2:]
    if len(rest) >= 2 and rest[0] in BUSINESS_GROUPS and not rest[1].startswith("-") \
            and "--help" not in rest:
        return f"{rest[0]}.{rest[1]}", environment
    return None, environment


def _log_call(argv, code, error, seconds):
    """配置了 callLog 时为业务命令追加一行 JSON；只记命令、环境、成败、耗时和错误类别，不记参数与结果。"""
    command, environment = _business_command(argv)
    if not command:
        return
    try:
        from .config import ConfigStore
        store = ConfigStore()
        path = store.settings()["callLog"]
        if not path:
            return
        if command != "docs.fetch":
            environment = store.resolve(environment)
        else:
            environment = None
        record = {"ts": datetime.now().astimezone().isoformat(timespec="seconds"), "skill": "signoz-query",
                  "tool": command, "env": environment, "ok": code == 0,
                  "ms": round(seconds * 1000), "cwd": os.getcwd()}
        if code:
            record["err"] = error or f"exit {code}"
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "a", encoding="utf-8") as stream:
            stream.write(json.dumps(record, ensure_ascii=False) + "\n")
    except Exception:
        pass  # 调用日志是附属功能，失败不影响查询结果


def _error_kind(exc):
    status = exc.details.get("httpStatus")
    if status:
        return f"HTTP {status}"
    reason = exc.details.get("reason")
    return f"{exc.code}({reason})" if reason else exc.code


def _run(argv):
    try:
        from .catalog import Catalog
        catalog = Catalog()
        if argv == ["doctor"]:
            status = doctor()
            emit(status)
            return (0 if status["ready"] else 5), None
        if argv == ["version"]:
            emit({"version": VERSION, "metadataVersion": METADATA_VERSION})
            return 0, None
        if argv == ["commands"]:
            emit(catalog.index())
            return 0, None
        if argv and argv[0] == "describe" and len(argv) in (2, 3) and (len(argv) == 2 or argv[2] == "--json"):
            emit(catalog.describe(argv[1]))
            return 0, None
        from .cli import cli
        cli.main(args=argv, standalone_mode=False)
        return 0, None
    except CliError as exc:
        print(json.dumps(exc.payload(), ensure_ascii=False), file=sys.stderr)
        return exc.exit_code, _error_kind(exc)
    except ImportError as exc:
        error = CliError("DEPENDENCY_MISSING", "缺少运行依赖，请确认后在本地虚拟环境安装 requirements.lock",
                         module=exc.name)
        print(json.dumps(error.payload(), ensure_ascii=False), file=sys.stderr)
        return error.exit_code, error.code
    except Exception as exc:
        try:
            import click
            if isinstance(exc, click.ClickException):
                error = CliError("INVALID_ARGUMENT", exc.format_message())
                print(json.dumps(error.payload(), ensure_ascii=False), file=sys.stderr)
                return error.exit_code, error.code
        except ImportError:
            pass
        diagnostic = SKILL_ROOT / "diagnostics.log"
        # 仅保存堆栈位置，不保存异常参数、配置或上游正文。
        diagnostic.write_text("".join(traceback.format_list(traceback.extract_tb(exc.__traceback__)))
                              + type(exc).__name__ + "\n", encoding="utf-8", newline="\n")
        print(json.dumps(CliError("INTERNAL_ERROR", "命令执行异常", diagnostic=str(diagnostic)).payload(),
                         ensure_ascii=False), file=sys.stderr)
        return 1, f"INTERNAL_ERROR({type(exc).__name__})"
