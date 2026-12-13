"""打包源码、假配置与命令资源；更新时保留 config/config.json 和 .venv。"""

import argparse
import json
from pathlib import Path
import runpy
import shutil
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skill/signoz-query"
sys.path.insert(0, str(SKILL / "scripts"))
from signoz_cli.config import ConfigStore

CONFIG_PATH = Path("config/config.json")


def files():
    for name in ("SKILL.md", "licenses/LICENSE", "requirements.lock"):
        yield SKILL / name
    yield SKILL / CONFIG_PATH
    for directory, suffixes in (("scripts", {".py"}), ("metadata", {".json"}), ("references", {".md"})):
        for path in sorted((SKILL / directory).rglob("*")):
            if path.is_file() and path.suffix in suffixes and path.name not in ("config.json",) and "__pycache__" not in path.parts:
                yield path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--install-to", type=Path, help="可选的 signoz-query 安装目录")
    args = parser.parse_args()
    # 根锁文件是唯一维护来源，发布时同步副本。
    shutil.copyfile(ROOT / "requirements.lock", SKILL / "requirements.lock")
    (SKILL / "licenses").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / "LICENSE", SKILL / "licenses/LICENSE")
    version = runpy.run_path(str(SKILL / "scripts/signoz_cli/__init__.py"))["VERSION"]
    selected = list(files())
    example = json.dumps(ConfigStore.example(), ensure_ascii=False, indent=2) + "\n"
    destination = ROOT / "dist" / ("signoz-query-" + version + ".zip")
    destination.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(destination, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in selected:
            relative = path.relative_to(SKILL)
            name = "signoz-query/" + relative.as_posix()
            if relative == CONFIG_PATH:
                archive.writestr(name, example.encode("utf-8"))
            else:
                archive.write(path, name)
    if args.install_to:
        install = args.install_to.expanduser().resolve()
        if install == SKILL.resolve():
            raise SystemExit("Install destination must differ from the source skill")
        config = install / CONFIG_PATH
        legacy_config = install / "config.json"
        if not config.exists() and legacy_config.is_file():
            config.parent.mkdir(parents=True, exist_ok=True)
            legacy_config.replace(config)
        for path in selected:
            relative = path.relative_to(SKILL)
            target = install / relative
            if relative == CONFIG_PATH and target.exists():
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            if relative == CONFIG_PATH:
                target.write_text(example, encoding="utf-8", newline="\n")
            else:
                shutil.copyfile(path, target)
        # 清除旧版已退役资源与重复声明文件。
        for relative in ("LICENSE", "data/docs.sqlite3", "data/source-manifest.json", "metadata/tools/docs-search.json", "references/docs-search.md",
                         "THIRD_PARTY_NOTICES.md"):
            (install / relative).unlink(missing_ok=True)
        data_directory = install / "data"
        if data_directory.is_dir() and not any(data_directory.iterdir()):
            data_directory.rmdir()
    print(json.dumps({"archive": str(destination), "files": len(selected),
                      "installedTo": str(args.install_to) if args.install_to else None}))


if __name__ == "__main__":
    main()
