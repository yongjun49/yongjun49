# Codeforces / BOJ 기록을 받아 프로필 카드(SVG)와 README를 다시 그린다. GitHub Actions가 1시간마다 실행.
import json, os, re, time, urllib.request, html
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.abspath(__file__))
KST = timezone(timedelta(hours=9))
CF, BOJ = '4luv1015', 'ckj31110'
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0 Safari/537.36'}
FONT = "-apple-system, 'Segoe UI', 'Apple SD Gothic Neo', 'Malgun Gothic', sans-serif"
THEME = {
    'light': dict(bg='#ffffff', line='#d0d7de', text='#1f2328', sub='#59636e', grid='#eaeef2', empty='#ebedf0'),
    'dark': dict(bg='#0d1117', line='#30363d', text='#e6edf3', sub='#8d96a0', grid='#21262d', empty='#161b22'),
}
TIER_NAMES = ['Unrated'] + [f'{t} {r}' for t in ['Bronze', 'Silver', 'Gold', 'Platinum', 'Diamond', 'Ruby'] for r in ['V', 'IV', 'III', 'II', 'I']]
TIER_COLOR = {'Bronze': '#ad5600', 'Silver': '#435f7a', 'Gold': '#ec9a00', 'Platinum': '#27e2a4', 'Diamond': '#00b4fc', 'Ruby': '#ff0062', 'Unrated': '#2d2d2d'}
# Codeforces 공식 등급 경계와 색 (선/글자색, 그래프 배경 띠색)
CF_RANKS = [(0, 'Newbie', '#808080', '#cccccc'), (1200, 'Pupil', '#008000', '#77ff77'), (1400, 'Specialist', '#03a89e', '#77ddbb'),
            (1600, 'Expert', '#0000ff', '#aaaaff'), (1900, 'Candidate Master', '#aa00aa', '#ff88ff'), (2100, 'Master', '#ff8c00', '#ffcc88'),
            (2300, 'International Master', '#ff8c00', '#ffbb55'), (2400, 'Grandmaster', '#ff0000', '#ff7777'), (2600, 'International Grandmaster', '#ff0000', '#ff3333'),
            (3000, 'Legendary Grandmaster', '#aa0000', '#aa0000')]


def get(url):
    for t in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                return r.read().decode('utf-8', 'ignore')
        except Exception:
            time.sleep(5 * (t + 1))
    raise RuntimeError(url)


def cf_rank(r):
    return [x for x in CF_RANKS if r >= x[0]][-1]


DARK_CF = {'#808080': '#9da5ae', '#008000': '#3fb950', '#0000ff': '#6b8cff', '#aa00aa': '#d670d6', '#aa0000': '#ff5c5c'}  # 다크 배경에서 안 보이는 색만 밝게


def cfc(col, c):
    return DARK_CF.get(col, col) if c['bg'] != '#ffffff' else col


def tier_color(level):
    return TIER_COLOR[TIER_NAMES[level or 0].split()[0]]


# ---------- data ----------
def load_cf():
    info = json.loads(get(f'https://codeforces.com/api/user.info?handles={CF}'))['result'][0]
    rating = json.loads(get(f'https://codeforces.com/api/user.rating?handle={CF}'))['result']
    subs = json.loads(get(f'https://codeforces.com/api/user.status?handle={CF}'))['result']
    solved = {}
    for s in sorted(subs, key=lambda s: s['creationTimeSeconds']):
        p = s['problem']; k = f"{p.get('contestId', '')}{p['index']}"
        if s.get('verdict') == 'OK' and k not in solved:
            solved[k] = {'t': s['creationTimeSeconds'], 'title': p['name'], 'rating': p.get('rating')}
    return info, rating, solved


def load_boj():
    path = os.path.join(ROOT, 'data', 'boj.json')
    data = json.load(open(path, encoding='utf-8'))
    top, newest = '', data['last_id']
    for _ in range(20):  # 맞은 제출만, 최신부터 이전 기록에 닿을 때까지
        page = get(f'https://www.acmicpc.net/status?user_id={BOJ}&result_id=4{top}')
        rows = re.findall(r'<tr id="solution-(\d+)".*?href="/problem/(\d+)"[^>]*title="([^"]*)".*?data-timestamp="(\d+)"', page, re.S)
        if not rows: break
        for sid, pid, title, ts in rows:
            sid = int(sid)
            if sid <= data['last_id']: break
            newest = max(newest, sid)
            if pid not in data['solved']: data['solved'][pid] = {'t': int(ts), 'title': html.unescape(title), 'tier': None}
            elif int(ts) < data['solved'][pid]['t']: data['solved'][pid]['t'] = int(ts)
        else:
            top = f'&top={int(rows[-1][0]) - 1}'; time.sleep(2); continue
        break
    data['last_id'] = newest
    json.dump(data, open(path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    data['profile'] = solvedac_profile() or data.get('profile')
    json.dump(data, open(path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    return data


def solvedac_profile():
    try:  # solved.ac가 GitHub Actions IP를 403으로 막음
        m = re.search(r'사용자는 ([A-Za-z]+ [IV]+), 레이팅 ([\d,]+)이며 문제 ([\d,]+)개', get(f'https://solved.ac/profile/{BOJ}'))
        return {'tier': m[1], 'rating': int(m[2].replace(',', '')), 'solved': int(m[3].replace(',', ''))}
    except Exception:
        pass
    try:  # 대신 solved.ac 값을 그려 주는 배지 SVG에서 읽음
        t = re.findall(r'>\s*([^<>\s][^<>]*?)\s*<', get(f'http://mazassumnida.wtf/api/generate_badge?boj={BOJ}'))
        m = re.fullmatch(r'([A-Za-z]+)([1-5])', t[0])
        num = lambda k: int(t[t.index(k) + 1].replace(',', ''))
        return {'tier': f"{m[1]} {['I', 'II', 'III', 'IV', 'V'][int(m[2]) - 1]}", 'rating': num('rate'), 'solved': num('solved')}
    except Exception:
        return None


# ---------- drawing ----------
def svg(w, h, body, c):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="{FONT}">'
            f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="6" fill="{c["bg"]}" stroke="{c["line"]}"/>{body}</svg>')


def text(x, y, s, size, fill, weight=400, anchor='start'):
    return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{html.escape(str(s))}</text>'


def overview(c, info, rating, boj, cf_count):
    W, H = 840, 170
    r = info.get('rating', 0); _, name, col, _ = cf_rank(r); col = cfc(col, c)
    b = [text(24, 34, 'Codeforces', 13, c['sub'], 600), text(196, 34, CF, 13, c['sub'], 400, 'end'),
         text(24, 84, f'{r}', 40, col, 700), text(24, 108, name, 14, col, 600),
         text(24, 134, f'탑레이팅 {info.get("maxRating", r)}   푼 문제 {cf_count:,}', 12, c['sub'])]
    hist = [x['newRating'] for x in rating[-20:]] or [r]
    lo, hi = min(hist) - 30, max(hist) + 30
    pts = ' '.join(f'{214 + i * 186 / max(len(hist) - 1, 1):.1f},{130 - (v - lo) / (hi - lo) * 70:.1f}' for i, v in enumerate(hist))
    b.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2" stroke-linejoin="round"/>')
    b.append(text(400, 146, '최근 20회', 10, c['sub'], 400, 'end'))
    b.append(f'<line x1="420" y1="20" x2="420" y2="150" stroke="{c["line"]}"/>')
    p = boj['profile']; tname = p['tier']; tc = TIER_COLOR[tname.split()[0]]
    b += [text(444, 34, 'BOJ', 13, c['sub'], 600), text(816, 34, BOJ, 13, c['sub'], 400, 'end'),
          text(444, 84, f'{p["rating"]:,}', 40, tc, 700), text(444, 108, tname, 14, tc, 600),
          text(444, 134, f'푼 문제 {p["solved"]:,}', 12, c['sub'])]
    cnt = {}
    for v in boj['solved'].values():
        if v.get('tier'): k = TIER_NAMES[v['tier']].split()[0]; cnt[k] = cnt.get(k, 0) + 1
    tot = sum(cnt.values()); x = 600
    for k in ['Bronze', 'Silver', 'Gold', 'Platinum', 'Diamond', 'Ruby']:
        n = cnt.get(k, 0)
        if not n: continue
        w = 216 * n / tot
        b.append(f'<rect x="{x:.1f}" y="70" width="{w:.1f}" height="10" fill="{TIER_COLOR[k]}"><title>{k} {n}</title></rect>')
        x += w
    y = 100
    for i, k in enumerate(['Bronze', 'Silver', 'Gold', 'Platinum', 'Diamond', 'Ruby']):
        xx = 600 + (i % 3) * 72; yy = y + (i // 3) * 20
        b.append(f'<rect x="{xx}" y="{yy - 8}" width="8" height="8" rx="2" fill="{TIER_COLOR[k]}"/>')
        b.append(text(xx + 12, yy, f'{k[0]} {cnt.get(k, 0)}', 11, c['sub']))
    return svg(W, H, ''.join(b), c)


def rating_graph(c, rating):
    W, H, L, R, T, B = 840, 260, 52, 20, 36, 30
    if not rating: return svg(W, H, text(W / 2, H / 2, '대회 기록 없음', 13, c['sub'], 400, 'middle'), c)
    vs = [x['newRating'] for x in rating]
    lo = max(0, (min(vs) - 150) // 100 * 100); hi = (max(vs) + 250) // 100 * 100
    t0, t1 = rating[0]['ratingUpdateTimeSeconds'], rating[-1]['ratingUpdateTimeSeconds']
    X = lambda t: L + (t - t0) / max(t1 - t0, 1) * (W - L - R)
    Y = lambda v: T + (hi - v) / (hi - lo) * (H - T - B)
    b = [text(20, 24, 'Codeforces 레이팅', 13, c['sub'], 600)]
    for i, (lb, _, _, band) in enumerate(CF_RANKS):
        ub = CF_RANKS[i + 1][0] if i + 1 < len(CF_RANKS) else 10 ** 5
        a, z = max(lb, lo), min(ub, hi)
        if a < z: b.append(f'<rect x="{L}" y="{Y(z):.1f}" width="{W - L - R}" height="{Y(a) - Y(z):.1f}" fill="{band}" opacity="0.28"/>')
    for v in range(int(lo), int(hi) + 1, 200):
        b.append(text(L - 8, Y(v) + 4, v, 10, c['sub'], 400, 'end'))
    for yr in range(datetime.fromtimestamp(t0, KST).year + 1, datetime.fromtimestamp(t1, KST).year + 1):
        x = X(datetime(yr, 1, 1, tzinfo=KST).timestamp())
        b.append(f'<line x1="{x:.1f}" y1="{T}" x2="{x:.1f}" y2="{H - B}" stroke="{c["line"]}" stroke-dasharray="3 3"/>' + text(x, H - 12, yr, 10, c['sub'], 400, 'middle'))
    pts = [(X(x['ratingUpdateTimeSeconds']), Y(x['newRating']), x) for x in rating]
    b.append(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y, _ in pts)}" fill="none" stroke="{c["text"]}" stroke-width="1.5" stroke-linejoin="round" opacity="0.75"/>')
    for x, y, e in pts:
        tip = f'{e["contestName"]} | {e["rank"]}등 | {e["newRating"]} ({e["newRating"] - e["oldRating"]:+d})'
        b.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="{cfc(cf_rank(e["newRating"])[2], c)}" stroke="{c["bg"]}" stroke-width="1"><title>{html.escape(tip)}</title></circle>')
    mx = max(pts, key=lambda p: p[2]['newRating'])
    b.append(text(mx[0], mx[1] - 9, mx[2]['newRating'], 11, c['text'], 600, 'middle'))
    return svg(W, H, ''.join(b), c)


def heatmap(c, days, title):
    W, H, cell, gap = 840, 168, 11, 3
    today = datetime.now(KST).date()
    start = today - timedelta(days=today.weekday() + 1 + 52 * 7)  # 일요일 시작, 53주
    greens = ['#9be9a8', '#40c463', '#30a14e', '#216e39'] if c['bg'] == '#ffffff' else ['#0e4429', '#006d32', '#26a641', '#39d353']
    b, total, last_month = [text(20, 24, title, 13, c['sub'], 600)], 0, None
    ox, oy = 44, 54
    d, last_w = start, -9
    while d <= today:
        w = (d - start).days // 7; wd = (d.weekday() + 1) % 7
        n = days.get(d.isoformat(), 0); total += n
        fill = c['empty'] if n == 0 else greens[0 if n == 1 else 1 if n <= 3 else 2 if n <= 6 else 3]
        b.append(f'<rect x="{ox + w * (cell + gap)}" y="{oy + wd * (cell + gap)}" width="{cell}" height="{cell}" rx="2" fill="{fill}"><title>{d} {n}문제</title></rect>')
        if wd == 0 and d.month != last_month:
            if w - last_w >= 3: b.append(text(ox + w * (cell + gap), oy - 8, f'{d.month}월', 10, c['sub'])); last_w = w  # 붙은 라벨 겹침 방지
            last_month = d.month
        d += timedelta(days=1)
    for wd, lb in [(1, '월'), (3, '수'), (5, '금')]:
        b.append(text(ox - 8, oy + wd * (cell + gap) + 10, lb, 10, c['sub'], 400, 'end'))
    b.append(text(W - 20, 24, f'최근 1년 {total}문제', 12, c['sub'], 400, 'end'))
    return svg(W, H, ''.join(b), c)


def bare(w, h, body):  # 배경 없는 SVG: README에서 줄마다 링크를 걸려고 쪼갠 조각
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="{FONT}">{body}</svg>'


ARCHIVE = 'https://github.com/yongjun49/algo-archive/tree/main'


def recent(c, cf_solved, boj, rating):
    """최근 푼 문제 6개(왼쪽)와 최근 대회 6개(오른쪽)를 줄 단위 SVG로. [(name, svg, link)]"""
    rows = [(v['t'], 'BOJ', k, v['title'], TIER_NAMES[v['tier']] if v.get('tier') else '', tier_color(v.get('tier')) if v.get('tier') else c['sub'], f'{ARCHIVE}/boj/{k}') for k, v in boj['solved'].items()]
    rows += [(v['t'], 'CF', k, v['title'], str(v['rating'] or ''), cfc(cf_rank(v['rating'])[2], c) if v.get('rating') else c['sub'], f'{ARCHIVE}/codeforces/{k}') for k, v in cf_solved.items()]
    rows = sorted(rows, reverse=True)[:6]
    sep = f'<line x1="0" y1="35.5" x2="400" y2="35.5" stroke="{c["grid"]}"/>'
    out = [('recent-head', bare(840, 40, text(4, 26, '최근 푼 문제', 13, c['sub'], 600) + text(424, 26, '최근 대회', 13, c['sub'], 600)
                                + text(820, 26, f'갱신 {datetime.now(KST):%m-%d %H:%M}', 10, c['sub'], 400, 'end')), None)]
    for i, (t, site, k, title, lv, col, link) in enumerate(rows):
        title = f'{k}  {title}'; title = title if len(title) <= 24 else title[:23] + '…'
        out.append((f'recent-p{i}', bare(420, 36, text(4, 23, datetime.fromtimestamp(t, KST).strftime('%y.%m.%d'), 12, c['sub']) + text(68, 23, site, 11, c['sub'], 600)
                                       + text(104, 23, title, 13, c['text']) + text(396, 23, lv, 11, col, 600, 'end') + sep), link))
    for i, e in enumerate(reversed(rating[-6:])):
        dlt = e['newRating'] - e['oldRating']
        name = e['contestName'].replace('Codeforces ', '').replace('Educational Codeforces Round', 'Edu Round')
        name = name if len(name) <= 27 else name[:26] + '…'
        out.append((f'recent-c{i}', bare(420, 36, text(4, 23, datetime.fromtimestamp(e['ratingUpdateTimeSeconds'], KST).strftime('%y.%m.%d'), 12, c['sub'])
                                       + text(68, 23, name, 13, c['text']) + text(316, 23, f'{e["rank"]}등', 12, c['sub'], 400, 'end')
                                       + text(396, 23, f'{dlt:+d}', 12, '#1a7f37' if dlt >= 0 else '#cf222e', 600, 'end') + sep),
                    f'https://codeforces.com/contest/{e["contestId"]}'))
    return out


def write_stats(info, rating, cf_solved, boj, days):
    """블로그(yongjun49.github.io)가 읽어 가는 기록 요약"""
    cnt = {}
    for v in boj['solved'].values():
        if v.get('tier'): k = TIER_NAMES[v['tier']].split()[0]; cnt[k] = cnt.get(k, 0) + 1
    rows = [(v['t'], 'BOJ', k, v['title'], f'https://www.acmicpc.net/problem/{k}') for k, v in boj['solved'].items()]
    cfurl = lambda k: 'https://codeforces.com/problemset/problem/' + '/'.join(re.match(r'(\d+)(.*)', k).groups())
    rows += [(v['t'], 'CF', k, v['title'], cfurl(k)) for k, v in cf_solved.items()]
    out = {
        'updated': datetime.now(KST).isoformat(timespec='minutes'),
        'cf': {'handle': CF, 'rating': info.get('rating', 0), 'max': info.get('maxRating', 0), 'rank': cf_rank(info.get('rating', 0))[1], 'solved': len(cf_solved),
               'history': [{'t': e['ratingUpdateTimeSeconds'], 'r': e['newRating'], 'd': e['newRating'] - e['oldRating'], 'name': e['contestName'], 'place': e['rank'], 'id': e['contestId']} for e in rating]},
        'boj': {'handle': BOJ, **boj['profile'], 'tiers': cnt},
        'days': days,
        'recent': [{'t': t, 'site': site, 'id': k, 'title': title, 'url': url} for t, site, k, title, url in sorted(rows, reverse=True)[:8]],
    }
    json.dump(out, open(os.path.join(ROOT, 'data', 'stats.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))


def main():
    info, rating, cf_solved = load_cf()
    boj = load_boj()
    days = {}
    for v in list(cf_solved.values()) + list(boj['solved'].values()):
        k = datetime.fromtimestamp(v['t'], KST).date().isoformat(); days[k] = days.get(k, 0) + 1
    write_stats(info, rating, cf_solved, boj, days)
    os.makedirs(os.path.join(ROOT, 'cards'), exist_ok=True)
    links = {}
    for mode, c in THEME.items():
        cards = [('overview', overview(c, info, rating, boj, len(cf_solved)), None), ('rating', rating_graph(c, rating), None),
                 ('heatmap', heatmap(c, days, '풀이 기록 (BOJ + Codeforces)'), None)] + recent(c, cf_solved, boj, rating)
        for name, s, link in cards:
            open(os.path.join(ROOT, 'cards', f'{name}-{mode}.svg'), 'w', encoding='utf-8').write(s)
            links[name] = link
    v = datetime.now(KST).strftime('%Y%m%d%H%M')  # 주소가 바뀌어야 브라우저가 옛 이미지를 다시 받음
    pic = lambda n, w='840': (f'<picture><source media="(prefers-color-scheme: dark)" srcset="cards/{n}-dark.svg?v={v}">'
                              f'<img src="cards/{n}-light.svg?v={v}" width="{w}" alt="{n}"></picture>')
    a = lambda n: f'<a href="{links[n]}">{pic(n, "50%")}</a>' if n in links else ''
    rows = '<br>\n'.join(a(f'recent-p{i}') + a(f'recent-c{i}') for i in range(6))
    open(os.path.join(ROOT, 'README.md'), 'w', encoding='utf-8').write(
        '\n\n'.join(pic(n) for n in ['overview', 'rating', 'heatmap']) + f"\n\n<p>\n{pic('recent-head', '100%')}<br>\n{rows}\n</p>" +
        f'\n\n[Codeforces](https://codeforces.com/profile/{CF})   [BOJ](https://www.acmicpc.net/user/{BOJ})   [solved.ac](https://solved.ac/profile/{BOJ})   [풀이 기록](https://github.com/yongjun49/algo-archive)\n')


if __name__ == '__main__':
    main()
