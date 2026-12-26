#!/usr/bin/env python3
"""从随附模板新建复现档案。已有路径一律保留。"""
import argparse
import re
import sys
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1] / "assets"
FILES = {
    "project-intake.md": "project-intake.md",
    "paper-triage.md": "paper-triage.md",
    "repro-log.md": "repro-log.md",
    "code-map.md": "code-map.md",
    "portfolio-readme.md": "README.md",
    "weekly-review.md": "notes/weekly-review.md",
    "difficulty-tracker.md": "notes/difficulty-tracker.md",
    "experiment-card.md": "experiments/experiment-card.md",
    "ablation-table.md": "experiments/ablation-table.md",
}
DEVICES = re.compile(r"(?i)(?:con|prn|aux|nul|conin\$|conout\$|(?:com|lpt)[0-9¹²³])")


def checked_name(value):
    # Keep Unicode and internal spaces. Reject aliases instead of silently renaming.
    if (not value or value != value.strip() or value.endswith(".")
            or value.startswith(".") or re.search(r'[\\/:*?"<>|\x00-\x1f\x7f]', value)
            or DEVICES.fullmatch(value.split(".", 1)[0].rstrip())):
        raise argparse.ArgumentTypeError("请使用单层项目名，避开路径分隔符、隐藏名和设备保留名。")
    return value


def create(root, name):
    # Read everything first so a damaged distribution cannot create a partial notebook.
    data = {dest: (ASSETS / src).read_text(encoding="utf-8").replace("<项目名>", name)
            for src, dest in FILES.items()}
    project = root.expanduser().resolve() / checked_name(name)
    project.mkdir(parents=True, exist_ok=False)
    for subdir in ("code", "env", "outputs", "experiments", "notes"):
        (project / subdir).mkdir()
    for dest, content in data.items():
        with (project / dest).open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(content)
    return project


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", type=checked_name, help="项目名，可含中文和空格")
    parser.add_argument("--root", type=Path, default=Path("projects"),
                        help="档案父目录，默认 ./projects")
    args = parser.parse_args()
    try:
        project = create(args.root, args.name)
    except FileExistsError as exc:
        print(f"路径已存在，未覆盖原文件。请更换名称或父目录。{exc.filename}", file=sys.stderr)
        return 1
    except (OSError, UnicodeError, RuntimeError) as exc:
        print(f"创建未完成，请检查模板及目标目录。{exc}", file=sys.stderr)
        return 1
    print(f"已创建复现档案 {project}")
    print(f"从 {project / 'project-intake.md'} 开始记录目标和验收条件。")
    return 0


if __name__ == "__main__":
    for output in (sys.stdout, sys.stderr):
        if hasattr(output, "reconfigure"):
            output.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.exit(main())
