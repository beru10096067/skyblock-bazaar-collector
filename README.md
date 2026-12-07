# skyblock-bazaar-collector

Hypixel SkyBlock の Bazaar を30分ごとに保存する、個人の研究用リポジトリ(市場シミュレーター用)。

- `collector/collect.py`：公式API `/v2/skyblock/bazaar`(キー不要)と、公式フォーラムのパッチノート欄・Alpha欄のスレッド一覧を取得する。標準ライブラリのみ。
- `.github/workflows/collect.yml`：毎時7分・37分(UTC)に実行して、`data/` にコミットする。手動実行も可(Actions → collect → Run workflow)。

## データ

| ファイル | 中身 |
| --- | --- |
| `data/bazaar/YYYY/MM/DD/HHMM.csv.gz` | 1回分の全品目。時刻は取得時刻(UTC)。1行目は `lastUpdated` と取得時刻 |
| `data/forum/threads.csv` | 新しく見つけたスレッド。`posted` は投稿時刻、`first_seen_utc` は最初に見つけた時刻 |
| `data/log.csv` | 実行ごとの成否 |

列の意味(APIの名前どおり。売り買いが逆に見えるので注意)：

- `sell_price`：即売りで受け取れる値(最高の買い注文)。`buy_price`：即買いで払う値(最安の売り注文)。
- `*_volume`・`*_orders`：板全体の数量・注文数。`*_moving_week`：7日間の約定量。
- `sell_sum_*`：買い注文の板の上位最大30段、`buy_sum_*`：売り注文の板の上位最大30段。それぞれ段数・最良の段の数量・30段合計の数量・30段目の価格。

## 量と費用の目安

- 1回あたり約60KB(gzip)なので、1日約3MB、1年で約1GB。1GBに近づいたら年ごとに新しいリポジトリへ分ける。
- GitHub Actions は非公開リポジトリだと無料枠を使う。GitHub Free の無料枠は月$12分で、Linuxなら約2,000分。1回1分で数えると、30分ごとの実行は月約1,440分になる。
