"""Cache public source files and record provenance; never fit or score models.

Usage: python3 scripts/collect.py elections
       python3 scripts/collect.py url KEY URL
Cached files are reused. Delete a specific cache file only to intentionally refresh it.
"""
from __future__ import annotations
import concurrent.futures
import hashlib
import json
from pathlib import Path
import sys
import time
import urllib.request
from urllib.parse import urlsplit, urlunsplit
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'data' / 'raw'
SOURCES = {
    'senate.tsv': 'https://dataverse.harvard.edu/api/access/datafile/13887039?format=original',
    'president.csv': 'https://dataverse.harvard.edu/api/access/datafile/13887042?format=original',
    'legislators_current.json': 'https://unitedstates.github.io/congress-legislators/legislators-current.json',
    'legislators_historical.json': 'https://unitedstates.github.io/congress-legislators/legislators-historical.json',
}

def fetch(key: str, url: str) -> dict:
    """Preserve bytes, request URL, retrieval time, media type and SHA256."""
    target = RAW / key
    meta_path = target.with_name(target.name + '.source.json')
    if target.exists() and meta_path.exists():
        return json.loads(meta_path.read_text())
    target.parent.mkdir(parents=True, exist_ok=True)
    error = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'BeyondTheOdds academic research data collection'})
            with urllib.request.urlopen(req, timeout=35) as response:
                body = response.read()
                meta = {'url': url, 'final_url': urlunsplit((*urlsplit(response.url)[:3], '', '')), 'retrieved_at': datetime.now(timezone.utc).isoformat(),
                        'content_type': response.headers.get('Content-Type'), 'bytes': len(body),
                        'sha256': hashlib.sha256(body).hexdigest()}
            target.write_bytes(body)
            meta_path.write_text(json.dumps(meta, indent=2) + '\n')
            return meta
        except Exception as exc:
            error = exc
            if attempt < 2:
                time.sleep(attempt + 1)
    failure = {'url': url, 'error': str(error), 'attempted_at': datetime.now(timezone.utc).isoformat()}
    target.with_name(target.name+'.failure.json').write_text(json.dumps(failure, indent=2)+'\n')
    return failure

def main():
    if sys.argv[1] == 'elections':
        jobs = SOURCES.items()
    elif sys.argv[1] == 'batch':
        jobs = json.loads((ROOT / sys.argv[2]).read_text()).items()
    elif sys.argv[1] == 'url':
        jobs = [(sys.argv[2], sys.argv[3])]
    else:
        raise SystemExit('Use elections or url KEY URL')
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda pair: (pair[0], fetch(*pair)), jobs))
    for key, result in results:
        print(key, json.dumps(result))
    if any('error' in result for _, result in results):
        raise SystemExit(1)

if __name__ == '__main__':
    main()
