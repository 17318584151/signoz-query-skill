#!/usr/bin/env python3
"""独立入口：先检查运行时，再按需导入命令依赖。

本 skill 的 .venv 存在而当前解释器不是它时，自动改用 .venv 运行，
因此可以直接执行本文件或经软链（如 PATH 里的 signoz-query）调用。
"""

import json
import os
import subprocess
import sys
from pathlib import Path


def venv_python():
    venv = Path(__file__).resolve().parents[1] / ".venv"
    python = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not python.is_file() or Path(sys.prefix).resolve() == venv.resolve():
        return None
    return python


def main():
    python = venv_python()
    if python and not os.environ.get("SIGNOZ_QUERY_NO_VENV"):
        command = [str(python), str(Path(__file__).resolve()), *sys.argv[1:]]
        if os.name == "nt":
            return subprocess.call(command)
        os.execv(command[0], command)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    if not (3, 11) <= sys.version_info[:2] < (3, 15):
        print(json.dumps({"error": {"code": "RUNTIME_UNSUPPORTED", "message":
              "需要 Python 3.11–3.14", "details": {"version": sys.version.split()[0]}}},
              ensure_ascii=False), file=sys.stderr)
        return 5
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from signoz_cli.bootstrap import run
    return run(sys.argv[1:])


if __name__ == "__main__":
    sys.exit(main())
