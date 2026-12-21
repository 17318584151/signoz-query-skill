"""无需第三方依赖的自发现、诊断与统一异常出口。"""

import importlib.metadata
import json
import sys
import traceback

from . import VERSION, METADATA_VERSION
from .errors import CliError
from .output import emit
from .paths import SKILL_ROOT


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
    try:
        from .catalog import Catalog
        catalog = Catalog()
        if argv == ["doctor"]:
            status = doctor()
            emit(status)
            return 0 if status["ready"] else 5
        if argv == ["version"]:
            emit({"version": VERSION, "metadataVersion": METADATA_VERSION})
            return 0
        if argv == ["commands"]:
            emit(catalog.index())
            return 0
        if argv and argv[0] == "describe" and len(argv) in (2, 3) and (len(argv) == 2 or argv[2] == "--json"):
            emit(catalog.describe(argv[1]))
            return 0
        from .cli import cli
        cli.main(args=argv, standalone_mode=False)
        return 0
    except CliError as exc:
        print(json.dumps(exc.payload(), ensure_ascii=False), file=sys.stderr)
        return exc.exit_code
    except ImportError as exc:
        error = CliError("DEPENDENCY_MISSING", "缺少运行依赖，请确认后在本地虚拟环境安装 requirements.lock",
                         module=exc.name)
        print(json.dumps(error.payload(), ensure_ascii=False), file=sys.stderr)
        return error.exit_code
    except Exception as exc:
        try:
            import click
            if isinstance(exc, click.ClickException):
                error = CliError("INVALID_ARGUMENT", exc.format_message())
                print(json.dumps(error.payload(), ensure_ascii=False), file=sys.stderr)
                return error.exit_code
        except ImportError:
            pass
        diagnostic = SKILL_ROOT / "diagnostics.log"
        # 仅保存堆栈位置，不保存异常参数、配置或上游正文。
        diagnostic.write_text("".join(traceback.format_list(traceback.extract_tb(exc.__traceback__)))
                              + type(exc).__name__ + "\n", encoding="utf-8", newline="\n")
        print(json.dumps(CliError("INTERNAL_ERROR", "命令执行异常", diagnostic=str(diagnostic)).payload(),
                         ensure_ascii=False), file=sys.stderr)
        return 1
