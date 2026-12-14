"""Refresh the AUTO part of MEMORY.md (the handoff file) from the repo's real state.

Run by .github/workflows/update-memory.yml. Standard library only. Never fails the
workflow over missing data: anything it can't read is shown as "unknown".
"""
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

START = "<!-- AUTO:START -->"
END = "<!-- AUTO:END -->"
ROOT = Path(__file__).resolve().parent.parent


def replace_block(text, block):
    """Swap what sits between the AUTO markers; everything else stays as written."""
    i, j = text.find(START), text.find(END)
    if i < 0 or j < i:
        raise ValueError("MEMORY.md has no AUTO:START / AUTO:END markers")
    return text[: i + len(START)] + "\n" + block.strip() + "\n" + text[j:]


def same_apart_from_time(a, b):
    """True when only the 'Refreshed automatically ...' line differs (no commit needed)."""
    strip = lambda t: re.sub(r"_Refreshed automatically [^_]*_", "", t)
    return strip(a) == strip(b)


def run(*cmd):
    try:
        out = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=60)
        return out.stdout.strip() if out.returncode == 0 else ""
    except Exception:
        return ""


def active_list(root=ROOT):
    src = (root / "bot/sim/concepts/__init__.py").read_text(encoding="utf-8")
    m = re.search(r"^ACTIVE\s*=\s*\[(.*?)\]", src, re.M | re.S)
    return re.findall(r"[\"'](\w+)[\"']", m.group(1)) if m else []


def recipes(folder):
    rows = []
    for p in sorted(folder.glob("*.json")):
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            d = {}
        rows.append((p.stem, d))
    return rows


def build(root=ROOT, upload_enabled="unknown", runs="", branches=""):
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [f"_Refreshed automatically {now}. Do not edit this part by hand._", ""]
    lines.append(f"- **UPLOAD_ENABLED** (daily uploads): `{upload_enabled}`")
    lines.append(f"- **ACTIVE patterns** (daily rotation): {', '.join(active_list(root)) or 'unknown'}")
    concepts = sorted(p.stem for p in (root / "bot/sim/concepts").glob("*.py") if not p.stem.startswith("_"))
    lines.append(f"- **All concepts in code** ({len(concepts)}): {', '.join(concepts)}")
    lines += ["", "**Queue (next videos, in order):**", ""]
    queue = recipes(root / "recipes/queue")
    lines += [f"- {s} — {d.get('concept', '?')} — {d.get('title', '')}" for s, d in queue] or ["- (empty)"]
    lines += ["", "**Last uploads (recipes/done):**", ""]
    done = recipes(root / "recipes/done")[-6:]
    lines += [f"- {s} — {d.get('concept', '?')} — https://youtu.be/{d['youtube_video_id']}"
              if d.get("youtube_video_id") else f"- {s} — {d.get('concept', '?')} — (no video id)"
              for s, d in done] or ["- (none)"]
    log = run("git", "log", "-10", "--invert-grep", "--grep=Update MEMORY.md (auto)",
              "--date=short", "--format=- %h %ad %s")
    lines += ["", "**Recent commits on main:**", "", log or "- unknown"]
    lines += ["", "**Branches:**", "", branches or "- unknown"]
    lines += ["", "**Recent workflow runs:**", "", runs or "- unknown"]
    return "\n".join(lines)


def main():
    path = ROOT / "MEMORY.md"
    if not path.exists():
        print("No MEMORY.md on this branch; nothing to do.")
        return 0
    block = build(
        upload_enabled=os.environ.get("UPLOAD_ENABLED") or "not set (off)",
        runs=os.environ.get("RUNS", ""),
        branches=os.environ.get("BRANCHES", ""),
    )
    old = path.read_text(encoding="utf-8")
    new = replace_block(old, block)
    if same_apart_from_time(old, new):
        print("Nothing new; MEMORY.md left as it is.")
    else:
        path.write_text(new, encoding="utf-8")
        print("MEMORY.md refreshed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
