#!/usr/bin/env python3
"""楽天市場の公開レビューページから、評価平均とレビュー件数だけを取得して stats.json を更新する。

- 認証情報は使わない（公開ページのみ）。
- 書き出すのは products.<key>.rating / count / updatedAt と最上位の updatedAt だけ。
- 取得・検証に失敗した商品は前回値を残し、その商品の updatedAt は更新しない
  （表示側は updatedAt が7日より古いと件数を隠す。古い値を最新に見せない）。
- 件数が前回より5%超減る、または30%超増えるときは異常として採用しない。
  正当な変動は workflow_dispatch の accept_count_change=true で1回だけ受け入れる。
- 1商品でも失敗したら終了コード 1（Actions の失敗通知）。
"""
import json
import os
import re
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

SHOP_ID = "437323"
PRODUCTS = {"sh-j001": "10000000", "sh-j002": "10000004"}
OUT = Path(__file__).resolve().parent.parent / "stats.json"
UA = "shojiki-review-stats/1.0 (+https://github.com/eda0825-spec/shojiki-review-stats)"
MAX_DROP, MAX_RISE = 0.05, 0.30
ACCEPT = os.environ.get("ACCEPT_COUNT_CHANGE", "") == "true"


def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "ja"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", errors="replace")


def fetch(item_number):
    raw = get(f"https://review.rakuten.co.jp/item/1/{SHOP_ID}_{item_number}/1.1/")
    if f"{SHOP_ID}_{item_number}" not in raw and item_number not in raw:
        raise RuntimeError("page does not reference the expected item")
    m = re.search(r'"reviewRatings"\s*:\s*\{[^{}]*?"average"\s*:\s*([0-9.]+)[^{}]*?"totalCount"\s*:\s*([0-9]+)', raw)
    if not m:
        raise RuntimeError("reviewRatings not found")
    rating, count = round(float(m.group(1)), 2), int(m.group(2))
    if not (1.0 <= rating <= 5.0) or count <= 0:
        raise RuntimeError(f"out of range rating={rating} count={count}")
    return rating, count


def main():
    old = {}
    try:
        old = json.loads(OUT.read_text(encoding="utf-8")).get("products", {}) if OUT.exists() else {}
    except Exception as e:
        print(f"WARN previous stats unreadable: {e}", file=sys.stderr)
    products, ok = {}, 0
    for key, num in PRODUCTS.items():
        prev = old.get(key) if isinstance(old.get(key), dict) else None
        try:
            rating, count = fetch(num)
            pc = prev.get("count") if prev else None
            if type(pc) is int and not ACCEPT and (count < pc * (1 - MAX_DROP) or count > pc * (1 + MAX_RISE)):
                raise RuntimeError(f"count change out of range {pc} -> {count} (rerun with accept_count_change=true if genuine)")
            products[key] = {"rating": rating, "count": count, "updatedAt": now_iso()}
            ok += 1
            print(f"OK {key}: {rating} / {count}")
        except Exception as e:
            print(f"WARN {key}: {e}", file=sys.stderr)
            if prev and all(k in prev for k in ("rating", "count", "updatedAt")):
                products[key] = {k: prev[k] for k in ("rating", "count", "updatedAt")}
    if not products:
        print("ERROR: no data", file=sys.stderr)
        return 1
    out = {"updatedAt": min(p["updatedAt"] for p in products.values()), "products": products}
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0 if ok == len(PRODUCTS) else 1


if __name__ == "__main__":
    sys.exit(main())
