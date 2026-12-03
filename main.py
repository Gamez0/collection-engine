"""Collect the latest published FRED DGS10 observation; never fabricate data."""
import csv
import datetime as dt
import io
import json
import math
import os
from pathlib import Path
import sys
import time
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

SOURCE = 'https://fred.stlouisfed.org/graph/fredgraph.csv?id=DGS10'
SERIES = 'https://fred.stlouisfed.org/series/DGS10'
DATA = Path(__file__).resolve().parent / 'data'
MAX_AGE_DAYS = 7  # initial guard, not a trading-calendar freshness SLA


def parse_csv(payload: str, today: dt.date) -> dict:
    reader = csv.DictReader(io.StringIO(payload.lstrip('\ufeff')))
    fields = reader.fieldnames or []
    date_field = next((f for f in ('observation_date', 'DATE') if f in fields), None)
    if not date_field or 'DGS10' not in fields:
        raise ValueError('unexpected CSV schema')
    values = {}
    for row in reader:
        raw = (row.get('DGS10') or '').strip()
        if raw in ('', '.'):
            continue
        date = dt.date.fromisoformat(row[date_field])
        value = float(raw)
        if not math.isfinite(value) or not -10 <= value <= 30 or date > today:
            raise ValueError('invalid value or future observation')
        if date in values and values[date] != value:
            raise ValueError('conflicting observations')
        values[date] = value
    if not values:
        raise ValueError('no valid observations')
    date = max(values)
    age = (today - date).days
    if age > MAX_AGE_DAYS:
        raise ValueError(f'observation too old: {age} calendar days')
    return {'series_id': 'DGS10', 'value': values[date], 'unit': 'percent_per_annum',
            'observation_date': date.isoformat(), 'observation_age_days': age,
            'frequency': 'daily', 'source': 'FRED / Federal Reserve Board',
            'source_url': SERIES, 'download_url': SOURCE}


def fetch() -> str:
    req = Request(SOURCE, headers={'User-Agent': 'collection-engine/0.1', 'Accept': 'text/csv'})
    with urlopen(req, timeout=20) as response:
        data = response.read(5_000_001)
        if len(data) > 5_000_000:
            raise ValueError('CSV exceeds size limit')
    return data.decode('utf-8-sig')


def write_json(path: Path, obj: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    os.replace(temp, path)


def run(data_dir=DATA, fetcher=fetch, now=None, sleeper=time.sleep) -> int:
    attempts = []
    for attempt in range(1, 4):
        try:
            payload = fetcher()
            retrieved = now or dt.datetime.now(dt.timezone.utc)
            record = parse_csv(payload, retrieved.astimezone(ZoneInfo('America/New_York')).date())
            stamp = retrieved.isoformat()
            record.update({'retrieved_at': stamp, 'schema_version': 1})
            attempts.append({'attempt': attempt, 'status': 'success'})
            write_json(data_dir / 'latest.json', record)
            write_json(data_dir / 'status.json', {'status': 'success', 'retrieved_at': stamp,
                       'observation_date': record['observation_date'], 'attempts': attempts,
                       'source_url': SOURCE})
            print(json.dumps(record, ensure_ascii=False))
            return 0
        except (OSError, ValueError, KeyError, csv.Error) as exc:
            attempts.append({'attempt': attempt, 'status': 'failed', 'error': str(exc)})
            if attempt < 3:
                sleeper(2 ** attempt)
    stamp = (now or dt.datetime.now(dt.timezone.utc)).isoformat()
    write_json(data_dir / 'status.json', {'status': 'failed', 'retrieved_at': stamp,
               'attempts': attempts, 'source_url': SOURCE})
    print(json.dumps(attempts, ensure_ascii=False), file=sys.stderr)
    return 1


if __name__ == '__main__':
    sys.exit(run())
