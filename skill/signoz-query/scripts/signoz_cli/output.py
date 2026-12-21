"""业务结果只输出一份 JSON，支持将完整结果保存到文件。"""

import json
import sys
from pathlib import Path


def emit(value, output_file=None):
    if output_file:
        text = json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)
        path = Path(output_file).expanduser().resolve()
        path.write_text(text + "\n", encoding="utf-8", newline="\n")
        data = value.get("data")
        summary = {"type": "array" if isinstance(data, list) else "object"}
        if isinstance(data, list):
            summary["items"] = len(data)
        elif isinstance(data, dict):
            summary["keys"] = list(data)
            summary["arrayItems"] = {key: len(items) for key, items in data.items() if isinstance(items, list)}
        print(json.dumps({"outputFile": str(path), "meta": value.get("meta", {}),
                          "summary": summary, "notes": value.get("notes", [])}, ensure_ascii=False))
    elif sys.stdout.isatty():
        print(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False))
    else:
        # 被程序或 Agent 读取时输出紧凑 JSON，体积约小三成；文件仍保留缩进，便于按行查看。
        print(json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False))


def result(command, data, *, environment=None, notes=None, **meta):
    return {"data": data, "meta": {"command": command,
            **({"environment": environment} if environment else {}), **meta}, "notes": notes or []}
