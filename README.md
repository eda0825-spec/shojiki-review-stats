# shojiki-review-stats

SHOJIKI 商品ページ（Shopify / 楽天GOLD）のレビュー表示用の公開データです。

- 中身は `stats.json` だけです。商品ごとの「楽天レビューの評価平均」「レビュー件数」「取得日時(UTC)」のみを置きます。
- 取得元は楽天市場の公開レビューページです。認証情報は使っていません。
- 顧客情報、注文番号、レビュー本文、不具合情報、売上、認証情報、社内資料は置きません。`scripts/validate.py` が許可した項目・値・ファイル以外を検出すると、コミット前（更新処理内）と push 後の CI で失敗します。
- 更新は GitHub Actions（6時間ごと）。件数の急減(5%超)・急増(30%超)は採用せず、手動実行の accept_count_change で1回だけ受け入れます。取得に失敗した商品は前回値を残し、その `updatedAt` は更新しません。表示側は `updatedAt` が古い場合に件数を出さない想定です。

参照URL（予定）: https://raw.githubusercontent.com/eda0825-spec/shojiki-review-stats/main/stats.json
