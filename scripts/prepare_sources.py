"""Prepare request inventories and extract BLS vintage tables from saved excerpts."""
import csv
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
YEARS = {2010:'10222010',2012:'10192012',2014:'10212014',2016:'10212016',2018:'10192018',2020:'10202020',2022:'10212022',2024:'10222024',2026:'10202026'}

def prepare():
    states = {r['state'].title():r['state_po'] for r in csv.DictReader((ROOT/'data/raw/president.csv').open())}
    observations = []
    for year, stamp in YEARS.items():
        path = ROOT/f'data/manual/bls/bls_{year}_web.txt'
        text = path.read_text()
        lines = {int(n):s for n,s in re.findall(r'^L(\d+): ?(.*)$', text, re.M)}
        start = min(n for n,s in lines.items() if re.search(r'Table [13]\.\s+Civilian labor force and unemployment by state',s))
        end = next((n for n in sorted(lines) if n>start and re.search(r'Table [24]\.\s+Civilian labor force',lines[n])), max(lines)+1)
        found = {}
        for n,s in sorted(lines.items()):
            if not start<n<end:
                continue
            if '|' in s:
                parts = [p.strip() for p in s.split('|')]
                name, numbers = parts[0],parts[1:]
            else:
                match = re.match(r'\s*([A-Za-z ]+)\.{2,}\s*(.*)', s)
                if not match:
                    continue
                name,numbers=match.group(1).strip(),match.group(2).split()
            if name not in states or name in ['District Of Columbia','Puerto Rico']:
                continue
            if len(numbers)!=12:
                raise ValueError(f'Unexpected BLS shape {year} {name}: {numbers}')
            previous,current = float(numbers[-4]),float(numbers[-1])
            state=states[name]
            record={'state':state,'election_year':year,'unemployment_reference_month':f'{year}-09',
                    'unemployment_rate':current,'unemployment_rate_previous_year':previous,
                    'unemployment_rate_change':round(current-previous,4),
                    'unemployment_release_date':f'{stamp[4:]}-{stamp[:2]}-{stamp[2:4]}',
                    'unemployment_source_url':f'https://www.bls.gov/news.release/archives/laus_{stamp}.htm',
                    'unemployment_vintage':'archived_pre_cutoff_release', 'source_line':n,
                    'source_excerpt_sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
            if state in found and found[state]!=record:
                raise ValueError(f'Duplicate BLS state {year} {state}')
            found[state]=record
        if len(found)!=50:
            raise ValueError(f'Expected 50 states for {year}, found {len(found)}; missing {set(states.values())-set(found)}')
        observations.extend(found.values())
    output=ROOT/'data/processed/unemployment.csv'
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open('w',newline='') as h:
        w=csv.DictWriter(h,fieldnames=list(observations[0]));w.writeheader();w.writerows(observations)
    requests={}
    for r in csv.DictReader((ROOT/'docs/market_coverage.csv').open()):
        state=r['state'];slug='alabama-senate-election-winner-154' if state=='alabama' else state+'-senate-election-winner'
        requests[f'markets/{state}_event.json']='https://gamma-api.polymarket.com/events?slug='+slug
        requests[f'markets/{state}_history.json']=r['history_url']
    (ROOT/'config/market_sources.json').write_text(json.dumps(requests,indent=2)+'\n')
    print(f'Extracted {len(observations)} archived state-year unemployment observations; prepared {len(requests)} market requests.')

if __name__=='__main__':prepare()
