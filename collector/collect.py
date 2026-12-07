"""Bazaar と公式フォーラムのスナップショットを保存する(GitHub Actions から30分ごとに実行)。

保存先:
  data/bazaar/YYYY/MM/DD/HHMM.csv.gz  全Bazaar品目の quick_status と板の上位30段の集計(1回分)
  data/forum/threads.csv              パッチノート欄・Alpha欄のスレッド(初めて見た時刻つき、追記のみ)
  data/log.csv                        実行ごとの結果(失敗も記録)

標準ライブラリだけで動く。フォーラムの取得に失敗しても Bazaar の保存は続ける。
"""
import csv, datetime as dt, gzip, html, io, json, os, re, sys, time, urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
UA = {'User-Agent': 'Mozilla/5.0 (personal research collector)'}
FORUMS = {
    'patch_notes': 'https://hypixel.net/forums/skyblock-patch-notes.158/',
    'alpha': 'https://hypixel.net/skyblock-alpha/',
}
# API の名前は売り買いが逆に見えるので、そのまま残す:
#   quick_status.sellPrice = 即売りで受け取れる値(最高の買い注文)、buyPrice = 即買いで払う値(最安の売り注文)
#   sell_summary = 買い注文の板(即売りの相手)、buy_summary = 売り注文の板(即買いの相手)
BZ_COLS = ['product_id', 'sell_price', 'buy_price', 'sell_volume', 'buy_volume', 'sell_moving_week', 'buy_moving_week',
           'sell_orders', 'buy_orders',
           'sell_sum_levels', 'sell_sum_top_amount', 'sell_sum_amount_30', 'sell_sum_worst_price',
           'buy_sum_levels', 'buy_sum_top_amount', 'buy_sum_amount_30', 'buy_sum_worst_price']


def get(url, tries=3):
    for i in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()
        except Exception as e:
            err = e
            time.sleep(10 * (i + 1))
    raise err


def bazaar(now):
    d = json.loads(get('https://api.hypixel.net/v2/skyblock/bazaar'))
    if not d.get('success'):
        raise RuntimeError('bazaar success=false')
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(['# lastUpdated_ms=%d fetched_utc=%s' % (d['lastUpdated'], now.isoformat())])
    w.writerow(BZ_COLS)
    for pid, v in sorted(d['products'].items()):
        q = v['quick_status']
        row = [pid, round(q['sellPrice'], 2), round(q['buyPrice'], 2), q['sellVolume'], q['buyVolume'],
               q['sellMovingWeek'], q['buyMovingWeek'], q['sellOrders'], q['buyOrders']]
        for side in ('sell_summary', 'buy_summary'):
            s = v.get(side) or []
            row += [len(s), s[0]['amount'] if s else 0, sum(x['amount'] for x in s),
                    round(s[-1]['pricePerUnit'], 2) if s else '']
        w.writerow(row)
    fn = os.path.join(ROOT, 'data', 'bazaar', now.strftime('%Y/%m/%d'), now.strftime('%H%M') + '.csv.gz')
    os.makedirs(os.path.dirname(fn), exist_ok=True)
    with gzip.GzipFile(fn, 'wb', mtime=0) as f:
        f.write(buf.getvalue().encode())
    return len(d['products'])


THREAD_RE = re.compile(r'<div class="structItem-title">.*?href="(/threads/[^"]+)"[^>]*>(.*?)</a>.*?<time[^>]*datetime="([^"]+)"', re.S)


def forums(now):
    fn = os.path.join(ROOT, 'data', 'forum', 'threads.csv')
    os.makedirs(os.path.dirname(fn), exist_ok=True)
    seen = set()
    if os.path.exists(fn):
        seen = {r['thread_id'] for r in csv.DictReader(open(fn))}
    new, errs = [], []
    for name, url in FORUMS.items():
        try:
            s = get(url).decode('utf-8', 'ignore')
        except Exception as e:
            errs.append(f'{name}: {e}')
            continue
        items = THREAD_RE.findall(s)
        if not items:
            errs.append(f'{name}: no threads parsed')
        for path, title, posted in items:
            tid = path.rstrip('/').split('.')[-1]
            if tid in seen:
                continue
            seen.add(tid)
            new.append({'thread_id': tid, 'forum': name, 'title': html.unescape(re.sub(r'\s+', ' ', title)).strip(),
                        'posted': posted, 'first_seen_utc': now.isoformat(), 'url': 'https://hypixel.net' + path})
    if new:
        exists = os.path.exists(fn)
        with open(fn, 'a', newline='') as f:
            w = csv.DictWriter(f, fieldnames=['thread_id', 'forum', 'title', 'posted', 'first_seen_utc', 'url'])
            if not exists:
                w.writeheader()
            w.writerows(new)
    return len(new), errs


def main():
    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    status, msg = 'ok', []
    try:
        n = bazaar(now)
        msg.append(f'bazaar {n}')
    except Exception as e:
        status = 'bazaar_failed'
        msg.append(f'bazaar error: {e}')
    try:
        n, errs = forums(now)
        msg.append(f'forum new {n}')
        msg += errs
    except Exception as e:
        msg.append(f'forum error: {e}')
    fn = os.path.join(ROOT, 'data', 'log.csv')
    exists = os.path.exists(fn)
    with open(fn, 'a', newline='') as f:
        w = csv.writer(f)
        if not exists:
            w.writerow(['utc', 'status', 'detail'])
        w.writerow([now.isoformat(), status, ' | '.join(msg)])
    print(status, msg)
    return 0 if status == 'ok' else 1


if __name__ == '__main__':
    sys.exit(main())
