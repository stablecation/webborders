"""Render docs/CONTRIBUTOR_TASKS.md from docs/contributor-tasks.json. Use --check in CI."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs" / "contributor-tasks.json"
TARGET = ROOT / "docs" / "CONTRIBUTOR_TASKS.md"
REQUIRED = ("id", "area", "difficulty", "title", "summary", "acceptance_criteria")


def render(data: dict) -> str:
    tasks = data["tasks"]
    lines = [
        "# Proposed contributor tasks",
        "",
        "<!-- Generated from contributor-tasks.json by scripts/render_contributor_tasks.py. Do not edit by hand. -->",
        "",
        f"{data['note']} {len(tasks)} tasks are listed. Each has acceptance criteria so reviewers and contributors agree on \"done\".",
        "",
        "| ID | Area | Level | Title |",
        "| --- | --- | --- | --- |",
    ]
    lines += [f"| {t['id']} | {t['area']} | {t['difficulty']} | {t['title']} |" for t in tasks]
    for t in tasks:
        lines += ["", f"## {t['id']} · {t['title']}", "", f"**Area:** {t['area']} · **Level:** {t['difficulty']}", "", t["summary"], "", "Acceptance criteria:", ""]
        lines += [f"- [ ] {c}" for c in t["acceptance_criteria"]]
        if t.get("files"):
            lines += ["", "Start in: " + ", ".join(f"`{f}`" for f in t["files"])]
    return "\n".join(lines) + "\n"


def main() -> int:
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    ids = [t["id"] for t in data["tasks"]]
    problems = [f"{t.get('id', '?')}: missing {k}" for t in data["tasks"] for k in REQUIRED if not t.get(k)]
    if len(ids) != len(set(ids)):
        problems.append("duplicate task ids")
    if problems:
        print("\n".join(problems), file=sys.stderr)
        return 1
    output = render(data)
    if "--check" in sys.argv:
        if not TARGET.is_file() or TARGET.read_text(encoding="utf-8") != output:
            print("docs/CONTRIBUTOR_TASKS.md is out of date; run python scripts/render_contributor_tasks.py", file=sys.stderr)
            return 1
        return 0
    TARGET.write_text(output, encoding="utf-8")
    print(f"wrote {TARGET.relative_to(ROOT)} ({len(ids)} tasks)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
