#!/usr/bin/env python3
"""stats.json に許可した項目以外が入っていないか、値が正しいかを検査する（公開データの混入防止）。
許可したファイル以外がリポジトリにあっても失敗させる。pre-push フックとしても使える（scripts/validate.py を .git/hooks/pre-push から呼ぶ）。"""
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ISO = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
ALLOWED_FILES = {"stats.json", "README.md", "scripts/update_stats.py", "scripts/validate.py",
                 ".github/workflows/update-stats.yml", ".github/workflows/validate.yml", ".gitignore"}
REQUIRED_PRODUCTS = {"sh-j001", "sh-j002"}
FUTURE_SLACK = timedelta(minutes=10)


def fail(msg):
    print("NG:", msg, file=sys.stderr)
    sys.exit(1)


def ts(v, where):
    if not isinstance(v, str) or not ISO.match(v):
        fail(f"{where} format")
    try:
        t = datetime.strptime(v, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        fail(f"{where} not a real date")
    if t > datetime.now(timezone.utc) + FUTURE_SLACK:
        fail(f"{where} in the future")
    return v


d = json.loads((ROOT / "stats.json").read_text(encoding="utf-8"))
if not isinstance(d, dict) or set(d) != {"updatedAt", "products"}:
    fail("top-level keys")
top = ts(d["updatedAt"], "updatedAt")
if not isinstance(d["products"], dict) or set(d["products"]) != REQUIRED_PRODUCTS:
    fail(f"product keys must be exactly {sorted(REQUIRED_PRODUCTS)}")
for k, p in d["products"].items():
    if not isinstance(p, dict) or set(p) != {"rating", "count", "updatedAt"}:
        fail(f"{k} keys")
    if type(p["rating"]) not in (int, float) or not 1 <= p["rating"] <= 5:
        fail(f"{k} rating")
    if type(p["count"]) is not int or p["count"] <= 0:
        fail(f"{k} count")
    ts(p["updatedAt"], f"{k}.updatedAt")
if top != min(p["updatedAt"] for p in d["products"].values()):
    fail("top-level updatedAt must equal the oldest product updatedAt")
r = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True)
if r.returncode != 0 or not r.stdout.strip():
    fail("git ls-files failed")
extra = [f for f in r.stdout.split() if f not in ALLOWED_FILES]
if extra:
    fail(f"unexpected files: {extra}")
print("OK")
