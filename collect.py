#!/usr/bin/env python3
"""Collects Tunisia airport METAR observations hourly (aviationweather.gov).
 data/latest.json = latest reading per station | data/archive/YYYY-MM-DD.json = daily archive"""
import json, math, os, sys, time, urllib.request, datetime as dt

IDS = ['DTTA', 'DTMB', 'DTNH', 'DTTJ', 'DTTX', 'DTTZ', 'DTTF', 'DTKA', 'DTTG', 'DTTB', 'DTTD']
CHUNKS = [IDS[i:i + 4] for i in range(0, len(IDS), 4)]
COVER = {'CLR': 0, 'SKC': 0, 'CAVOK': 0, 'NSC': 0, 'FEW': 19, 'SCT': 44, 'BKN': 75, 'OVC': 100}


def num(v):
    return v if isinstance(v, (int, float)) else None


def rh(t, d):
    if t is None or d is None:
        return None
    f = lambda x: math.exp(17.625 * x / (243.04 + x))
    return round(min(100.0, 100 * f(d) / f(t)), 1)


def vis_m(v):
    if isinstance(v, str):
        return 10000 if v.strip().endswith('+') else None
    return None if v is None else int(round(v * 1609.34))


def conv(o):
    t, d = num(o.get('temp')), num(o.get('dewp'))
    kt = num(o.get('wspd'))
    wd = o.get('wdir')
    return dict(
        wigos=o['icaoId'],
        time=dt.datetime.fromtimestamp(o['obsTime'], dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:00Z'),
        name=(o.get('name') or '').strip(), lat=o.get('lat'), lon=o.get('lon'), elev=o.get('elev'),
        temp=t, dew=d, rh=rh(t, d), p_station=None, p_msl=num(o.get('altim')),
        wind_dir=num(wd), wind_ms=None if kt is None else round(kt * 0.5144, 1),
        vis_m=vis_m(o.get('visib')), cloud_pct=COVER.get(o.get('cover')), rain_mm=None)


def load(path, default):
    try:
        return json.load(open(path, encoding='utf-8'))
    except Exception:
        return default


def fetch(ids):
    url = 'https://aviationweather.gov/api/data/metar?ids=%s&format=json&hours=6' % ','.join(ids)
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'tunisia-weather-data'})
            with urllib.request.urlopen(req, timeout=30) as r:
                raw = r.read()
            return json.loads(raw) if raw.strip() else []
        except Exception as e:
            print('fetch', ids, 'attempt', attempt + 1, 'failed:', e)
            time.sleep(5 * (attempt + 1))
    return []


def main():
    rows = []
    for ids in CHUNKS:
        rows += [conv(o) for o in fetch(ids) if (o.get('name') or '').endswith(', TN')]
    if not rows:
        print('no observations')
        sys.exit(0)
    os.makedirs('data/archive', exist_ok=True)
    by_day = {}
    for o in rows:
        by_day.setdefault(o['time'][:10], []).append(o)
    for day, new in by_day.items():
        path = 'data/archive/%s.json' % day
        merged = {(o['wigos'], o['time']): o for o in load(path, [])}
        for o in new:
            merged[(o['wigos'], o['time'])] = o
        json.dump(sorted(merged.values(), key=lambda o: (o['time'], o['wigos'])), open(path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    latest = {}
    for o in rows:
        if o['wigos'] not in latest or o['time'] > latest[o['wigos']]['time']:
            latest[o['wigos']] = o
    # keep previous latest reading for a station whose chunk failed this time
    prev = load('data/latest.json', {}).get('stations', [])
    for o in prev:
        latest.setdefault(o['wigos'], o)
    json.dump({'updated': dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:00Z'), 'stations': sorted(latest.values(), key=lambda o: o['wigos'])},
              open('data/latest.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    # delete archive older than 10 days
    cutoff = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=10)).strftime('%Y-%m-%d')
    for f in os.listdir('data/archive'):
        if f[:10] < cutoff:
            os.remove(os.path.join('data/archive', f))
    print('stations:', len(latest), 'rows:', len(rows))


if __name__ == '__main__':
    main()
#!/usr/bin/env python3
"""Collects Tunisia airport METAR observations hourly (aviationweather.gov).
 data/latest.json = latest reading per station | data/archive/YYYY-MM-DD.json = daily archive"""
import json, math, os, urllib.request, datetime as dt

IDS = ['DTTA', 'DTMB', 'DTNH', 'DTTJ', 'DTTX', 'DTTZ', 'DTTF', 'DTKA', 'DTTG', 'DTTB', 'DTTD']
URL = 'https://aviationweather.gov/api/data/metar?ids=%s&format=json&hours=6' % ','.join(IDS)
COVER = {'CLR': 0, 'SKC': 0, 'CAVOK': 0, 'NSC': 0, 'FEW': 19, 'SCT': 44, 'BKN': 75, 'OVC': 100}


def num(v):
    return v if isinstance(v, (int, float)) else None


def rh(t, d):
    if t is None or d is None:
        return None
    f = lambda x: math.exp(17.625 * x / (243.04 + x))
    return round(min(100.0, 100 * f(d) / f(t)), 1)


def vis_m(v):
    if isinstance(v, str):
        return 10000 if v.strip().endswith('+') else None
    return None if v is None else int(round(v * 1609.34))


def conv(o):
    t, d = num(o.get('temp')), num(o.get('dewp'))
    kt = num(o.get('wspd'))
    wd = o.get('wdir')
    return dict(
        wigos=o['icaoId'],
        time=dt.datetime.fromtimestamp(o['obsTime'], dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:00Z'),
        name=(o.get('name') or '').strip(), lat=o.get('lat'), lon=o.get('lon'), elev=o.get('elev'),
        temp=t, dew=d, rh=rh(t, d), p_station=None, p_msl=num(o.get('altim')),
        wind_dir=num(wd), wind_ms=None if kt is None else round(kt * 0.5144, 1),
        vis_m=vis_m(o.get('visib')), cloud_pct=COVER.get(o.get('cover')), rain_mm=None)


def load(path, default):
    try:
        return json.load(open(path, encoding='utf-8'))
    except Exception:
        return default


def main():
    req = urllib.request.Request(URL, headers={'User-Agent': 'tunisia-weather-data'})
    with urllib.request.urlopen(req, timeout=30) as r:
        rows = [conv(o) for o in json.load(r) if (o.get('name') or '').endswith(', TN')]
    if not rows:
        print('no observations')
        return
    os.makedirs('data/archive', exist_ok=True)
    by_day = {}
    for o in rows:
        by_day.setdefault(o['time'][:10], []).append(o)
    for day, new in by_day.items():
        path = 'data/archive/%s.json' % day
        merged = {(o['wigos'], o['time']): o for o in load(path, [])}
        for o in new:
            merged[(o['wigos'], o['time'])] = o
        json.dump(sorted(merged.values(), key=lambda o: (o['time'], o['wigos'])), open(path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    latest = {}
    for o in rows:
        if o['wigos'] not in latest or o['time'] > latest[o['wigos']]['time']:
            latest[o['wigos']] = o
    json.dump({'updated': dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:00Z'), 'stations': sorted(latest.values(), key=lambda o: o['wigos'])},
              open('data/latest.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    # delete archive older than 10 days
    cutoff = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=10)).strftime('%Y-%m-%d')
    for f in os.listdir('data/archive'):
        if f[:10] < cutoff:
            os.remove(os.path.join('data/archive', f))
    print('stations:', len(latest), 'rows:', len(rows))


if __name__ == '__main__':
    main()
