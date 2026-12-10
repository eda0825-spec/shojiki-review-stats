#!/usr/bin/env python3
"""楽天市場の公開レビューページから、評価平均とレビュー件数だけを取得して stats.json を更新する。

- 認証情報は使わない（公開ページのみ）。
- 書き出すのは products.<key>.rating / count / updatedAt と最上位の updatedAt だけ。
- 取得や検証に失敗した商品は前回値を残し、その商品の updatedAt も更新しない。
  （表示側は updatedAt が古ければ件数を隠す。古い値を「最新」に見せない）
- 全商品が失敗したら終了コード 1（Actions の失敗通知が飛ぶ）。
"""
import json
import re
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

SHOP_ID = "437323"
PRODUCTS = {"sh-j001": "10000000", "sh-j002": "10000004"}
OUT = Path(__file__).resolve().parent.parent / "stats.json"
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")
MAX_DROP_RATIO = 0.05  # 件数が前回より5%超減ったら異常として採用しない


def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "ja"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", errors="replace")


def fetch(item_number):
    raw = get(f"https://review.rakuten.co.jp/item/1/{SHOP_ID}_{item_number}/1.1/")
    m = re.search(r'"reviewRatings"\s*:\s*\{[^{}]*?"average"\s*:\s*([0-9.]+)[^{}]*?"totalCount"\s*:\s*([0-9]+)', raw)
    if not m:
        raise RuntimeError("reviewRatings not found")
    rating, count = round(float(m.group(1)), 2), int(m.group(2))
    if not (1.0 <= rating <= 5.0) or count <= 0:
        raise RuntimeError(f"out of range rating={rating} count={count}")
    return rating, count


def main():
    old = {}
    if OUT.exists():
        try:
            old = json.loads(OUT.read_text(encoding="utf-8")).get("products", {})
        except Exception:
            old = {}
    products, ok = {}, 0
    for key, num in PRODUCTS.items():
        prev = old.get(key)
        try:
            rating, count = fetch(num)
            if prev and isinstance(prev.get("count"), int) and count < prev["count"] * (1 - MAX_DROP_RATIO):
                raise RuntimeError(f"count dropped {prev['count']} -> {count}")
            products[key] = {"rating": rating, "count": count, "updatedAt": now_iso()}
            ok += 1
            print(f"OK {key}: {rating} / {count}")
        except Exception as e:
            print(f"WARN {key}: {e}", file=sys.stderr)
            if prev:
                products[key] = {k: prev[k] for k in ("rating", "count", "updatedAt") if k in prev}
    if not products:
        print("ERROR: no data", file=sys.stderr)
        return 1
    # 最上位の updatedAt は「最も古い商品」の時刻。どれか1つでも古ければ古いと分かるようにする
    out = {"updatedAt": min(p["updatedAt"] for p in products.values()), "products": products}
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0 if ok == len(PRODUCTS) else 1


if __name__ == "__main__":
    sys.exit(main())
