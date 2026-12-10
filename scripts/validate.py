#!/usr/bin/env python3
"""stats.json に許可した項目以外が入っていないかを検査する（公開データの混入防止）。
リポジトリ内に stats.json / README.md / LICENSE / scripts / .github 以外のファイルがあっても失敗させる。"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ISO = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
ALLOWED_FILES = {"stats.json", "README.md", "scripts/update_stats.py", "scripts/validate.py",
                 ".github/workflows/update-stats.yml", ".github/workflows/validate.yml", ".gitignore"}
ALLOWED_KEYS = {"sh-j001", "sh-j002"}


def fail(msg):
    print("NG:", msg, file=sys.stderr)
    sys.exit(1)


d = json.loads((ROOT / "stats.json").read_text(encoding="utf-8"))
if set(d) != {"updatedAt", "products"}:
    fail(f"top-level keys {sorted(d)}")
if not ISO.match(str(d["updatedAt"])):
    fail("updatedAt format")
if not set(d["products"]) <= ALLOWED_KEYS:
    fail(f"product keys {sorted(d['products'])}")
for k, p in d["products"].items():
    if set(p) != {"rating", "count", "updatedAt"}:
        fail(f"{k} keys {sorted(p)}")
    if not isinstance(p["rating"], (int, float)) or not 1 <= p["rating"] <= 5:
        fail(f"{k} rating")
    if not isinstance(p["count"], int) or p["count"] <= 0:
        fail(f"{k} count")
    if not ISO.match(str(p["updatedAt"])):
        fail(f"{k} updatedAt")
files = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True).stdout.split()
extra = [f for f in files if f not in ALLOWED_FILES]
if extra:
    fail(f"unexpected files: {extra}")
print("OK")
