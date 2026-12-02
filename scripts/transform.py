"""Construct auditable race records and features without fitting any models.

Run: python3 scripts/transform.py
Inputs are cached source bytes and explicit manual audit tables.
"""
from __future__ import annotations
import collections
import csv
from datetime import date, datetime, timedelta, timezone
import json
from pathlib import Path
import re
import unicodedata
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
RAW, PROCESSED = ROOT / 'data/raw', ROOT / 'data/processed'
DESIGN = json.loads((ROOT / 'config/research_design.json').read_text())
FEATURES = DESIGN['features'] + [DESIGN['historically_validated_candidate_feature']]
FINAL_STATUSES = {'certified', 'official_certified', 'official_results_date_not_verified',
                  'official_published_certification_date_not_verified', 'official_state_canvass_date_not_verified',
                  'official_state_summary_date_not_verified', 'official_state_statistics_date_not_verified'}

def read_csv(path):
    if not path.exists():
        return []
    with path.open(newline='', encoding='utf-8-sig') as handle:
        return list(csv.DictReader(handle))

def write_csv(path, rows, fields=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    if fields is None:
        fields = list(dict.fromkeys(key for row in rows for key in row))
    with path.open('w', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

def normalize(name):
    name = unicodedata.normalize('NFKD', name).encode('ascii', 'ignore').decode().upper()
    return ' '.join(re.findall(r'[A-Z]+', name))

def election_day(year):
    """Federal regular election: Tuesday following the first Monday in November."""
    first = date(year, 11, 1)
    monday = first + timedelta(days=(0-first.weekday()) % 7)
    return monday + timedelta(days=1)

def cutoff_for(year):
    day = election_day(year) - timedelta(days=7)
    return datetime(day.year, day.month, day.day, 12, tzinfo=ZoneInfo('America/New_York'))

def structural_exclusions(state, year, special):
    """Rules are based on election systems, never on observed margins or errors."""
    reasons = []
    if special:
        reasons.append('special_election')
    if state == 'GA':
        reasons.append('general_runoff_system')
    if state == 'LA' and 2011 <= year <= 2024:
        reasons.append('jungle_general_system')
    if (state == 'ME' and year >= 2018) or (state == 'AK' and year >= 2022):
        reasons.append('ranked_choice_system')
    return reasons

def aggregate_candidates(rows):
    """Combine fusion ballot lines by candidate, carrying their major-party identity."""
    candidates = {}
    for row in rows:
        key = normalize(row['candidate'])
        if not key or any(term in key for term in ['OVERVOTES', 'UNDERVOTES', 'OVER VOTES', 'UNDER VOTES', 'BLANK BALLOTS', 'BLANK VOTE']):
            continue
        c = candidates.setdefault(key, {'name': row['candidate'], 'votes': 0, 'parties': set()})
        c['votes'] += int(float(row['candidatevotes']))
        party = row['party_detailed'].upper()
        if party in ['DEMOCRAT', 'DEMOCRATIC', 'DEMOCRATIC-FARMER-LABOR']:
            party = 'DEMOCRAT'
        elif party != 'REPUBLICAN':
            party = row['party_simplified'].upper()
        if row['writein'].lower() == 'true':
            party = 'OTHER'  # A party label is not proof of party nomination.
        corrections = {(r['state'], r['election_year'], normalize(r['candidate'])): r['party'] for r in read_csv(ROOT/'data/manual/party_corrections.csv')}
        party = corrections.get((row['state_po'], row['year'], key), party)
        c['parties'].add(party)
    for c in candidates.values():
        major = c['parties'] & {'DEMOCRAT', 'REPUBLICAN'}
        c['party'] = next(iter(major)) if len(major) == 1 else 'OTHER'
        c['party_conflict'] = len(major) > 1
    return list(candidates.values())

def serving_incumbent(people, state, senate_class, cutoff):
    matches = []
    for person in people:
        for term in person['terms']:
            if (term['type'] == 'sen' and term['state'] == state and term.get('class') == senate_class
                and term['start'] <= cutoff.date().isoformat() < term['end']):
                matches.append((person, term))
    # De-duplicate a person if overlapping source terms ever occur.
    unique = {p['id']['bioguide']: (p, t) for p, t in matches}
    if len(unique) > 1:
        raise ValueError(f'Multiple serving senators for {state} class {senate_class}')
    return next(iter(unique.values())) if unique else (None, None)

def incumbency(people, state, senate_class, cutoff, candidates):
    person, term = serving_incumbent(people, state, senate_class, cutoff)
    if person is None:
        return {'incumbent_name': '', 'incumbent_party': '', 'incumbent_match_status': 'vacant_or_source_gap',
                'democratic_incumbent_running': '', 'republican_incumbent_running': ''}
    last = normalize(person['name']['last']).split()
    matches = [c for c in candidates if all(token in normalize(c['name']).split() for token in last)]
    if len(matches) > 1:
        # A generic write-in bucket must never count as a second named candidate.
        raise ValueError(f'Ambiguous incumbent match: {state} {cutoff.year} {matches}')
    running = bool(matches)
    party = term['party']
    return {'incumbent_name': person['name'].get('official_full', person['name']['first']+' '+person['name']['last']),
            'incumbent_party': party, 'incumbent_bioguide': person['id']['bioguide'],
            'incumbent_term_start': term['start'], 'incumbent_term_end': term['end'],
            'incumbent_match_status': 'surname_match' if running else 'not_on_general_ballot',
            'incumbent_candidate_name': matches[0]['name'] if running else '',
            'democratic_incumbent_running': int(running and party == 'Democrat'),
            'republican_incumbent_running': int(running and party == 'Republican')}

def main():
    people = json.loads((RAW/'legislators_current.json').read_text()) + json.loads((RAW/'legislators_historical.json').read_text())
    senators = list(csv.DictReader((RAW/'senate.tsv').open()))
    presidents = read_csv(RAW/'president.csv')
    pres_votes = collections.defaultdict(lambda: collections.Counter())
    state_info = {}
    for r in presidents:
        state_info[r['state_po']] = (r['state'], str(int(r['state_fips'])).zfill(2))
        if r['party_simplified'] in ['DEMOCRAT', 'REPUBLICAN']:
            pres_votes[(r['state_po'], int(r['year']))][r['party_simplified']] += int(float(r['candidatevotes']))
    groups = collections.defaultdict(list)
    for r in senators:
        year = int(r['year'])
        if year in DESIGN['years'] and r['stage'].lower() == 'gen':
            groups[(r['state_po'], year, r['special'].lower() == 'true')].append(r)
    # Test outcomes are sourced only from independently reviewed official state records.
    official = {r['state']: r for r in read_csv(ROOT/'data/manual/official_2026.csv')}
    nominees = read_csv(ROOT/'data/manual/nominees_2026.csv')
    test_candidates = collections.defaultdict(list)
    for r in nominees:
        test_candidates[r['state']].append({'name': r['candidate'], 'party': r['party'], 'votes': None})
    markets = {r['state']: r for r in read_csv(ROOT/'data/processed/market_audit.csv')}
    unemployment = {(r['state'], int(r['election_year'])): r for r in read_csv(ROOT/'data/processed/unemployment.csv')}
    historical_checks = {(r['state'], int(r['election_year'])): r for r in read_csv(ROOT/'data/manual/historical_outcome_checks.csv')}
    manifest = []
    historical_candidates = []
    for (state, year, special), rows in sorted(groups.items(), key=lambda x: (x[0][1], x[0][0], x[0][2])):
        cs = aggregate_candidates(rows)
        senate_class = ((year-2010)//2+2) % 3 + 1 if not special else ''
        manifest.append((state, year, special, senate_class, cs, rows))
    for state, cs in sorted(test_candidates.items()):
        special = state in ['FL', 'OH']
        manifest.append((state, 2026, special, 3 if special else 2, cs, []))
    records, exclusions, candidate_audit = [], [], []
    for state, year, special, senate_class, cs, raw_rows in manifest:
        cutoff = cutoff_for(year)
        rid = f'{state}-{year}-C{senate_class or "unknown"}-'+('special' if special else 'regular')
        reasons = structural_exclusions(state, year, special)
        dem = [c for c in cs if c['party'] == 'DEMOCRAT']
        rep = [c for c in cs if c['party'] == 'REPUBLICAN']
        if len(dem) != 1 or len(rep) != 1:
            reasons.append('requires_one_nominee_each_major_party')
        if any(c.get('party_conflict') for c in cs):
            reasons.append('candidate_party_conflict')
        for reason in reasons:
            exclusions.append({'race_id': rid, 'state': state, 'election_year': year, 'reason': reason})
        for c in cs:
            candidate_audit.append({'race_id': rid, 'candidate': c['name'], 'party': c['party'], 'votes': c['votes']})
        if reasons:
            continue
        prior = max(py for st, py in pres_votes if st == state and py < year)
        pv = pres_votes[(state, prior)]
        previous_margin = 100*(pv['DEMOCRAT']-pv['REPUBLICAN']) / (pv['DEMOCRAT']+pv['REPUBLICAN'])
        record = {'race_id': rid, 'state': state, 'state_name': state_info[state][0], 'state_fips': state_info[state][1],
                  'senate_class': senate_class, 'election_year': year, 'election_date': election_day(year).isoformat(),
                  'forecast_cutoff': cutoff.astimezone(timezone.utc).isoformat(),
                  'split': next(name for name, years in DESIGN['splits'].items() if year in years),
                  'is_special_election': 0, 'democratic_candidate': dem[0]['name'], 'republican_candidate': rep[0]['name'],
                  'previous_presidential_year': prior, 'previous_presidential_margin': previous_margin,
                  'presidential_result_known_by': f'{prior+1}-01-20',
                  'president_democrat': int(2010 <= year <= 2016 or 2022 <= year <= 2024), 'is_midterm': int(year % 4 == 2)}
        record['president_democrat_x_midterm'] = record['president_democrat'] * record['is_midterm']
        record.update(incumbency(people, state, senate_class, cutoff, cs))
        u = unemployment.get((state, year), {})
        for field in ['unemployment_rate', 'unemployment_rate_previous_year', 'unemployment_rate_change', 'unemployment_reference_month',
                      'unemployment_release_date', 'unemployment_source_url', 'unemployment_vintage']:
            record[field] = u.get(field, '')
        outcome = official.get(state, {}) if year == 2026 else {}
        if year < 2026:
            winner = max(cs, key=lambda c: c['votes'])
            record.update(democratic_votes=dem[0]['votes'], republican_votes=rep[0]['votes'],
                          democratic_win=int(winner['party']=='DEMOCRAT'), winner=winner['name'],
                          result_status='MEDSL unofficial flag present' if any(r['unofficial'].lower()=='true' for r in raw_rows) else 'MEDSL official-source compilation',
                          result_source='https://doi.org/10.7910/DVN/PEJ5QU')
            if 'unofficial' in record['result_status']:
                check = historical_checks[(state, year)]
                assert int(check['democratic_win']) == record['democratic_win'], rid
                record.update(result_status='MEDSL provisional vote counts; binary outcome officially cross-checked',
                              outcome_crosscheck_source=check['source_url'], source_locator=check['source_locator'])
        else:
            record.update({k: outcome.get(k, '') for k in ['democratic_votes', 'republican_votes', 'democratic_win', 'winner',
                                                         'result_status', 'certification_date', 'result_source', 'source_locator']})
            # Preserve a provisional leader separately; it is not a final test label.
            record['provisional_democratic_win'] = record['democratic_win']
            if record['result_status'] not in FINAL_STATUSES:
                record['democratic_win'] = ''
            if not outcome:
                record['result_status'] = 'pending_official_statewide_verification'
        market = markets.get(state, {}) if year == 2026 else {}
        for key in ['market_id', 'market_probability', 'market_timestamp', 'market_token_id', 'market_match_status', 'market_price_type']:
            record[key] = market.get(key, '')
        missing = [field for field in DESIGN['features'] if record.get(field, '') == '']
        record['missing_core_features'] = ';'.join(missing)
        record['feature_complete'] = int(not missing)
        record['official_source_checked'] = int(bool(record.get('result_source')))
        record['outcome_final_verified'] = int(record.get('democratic_win') != '' and bool(record.get('result_source')))
        record['matched_test_ready'] = int(year == 2026 and not missing and record['outcome_final_verified'] and market.get('market_match_status') == 'compatible')
        records.append(record)
    PROCESSED.mkdir(parents=True, exist_ok=True)
    write_csv(PROCESSED/'master.csv', records)
    write_csv(PROCESSED/'race_exclusions.csv', exclusions)
    write_csv(PROCESSED/'candidate_audit.csv', candidate_audit)
    write_csv(PROCESSED/'features.csv', [{k:r.get(k,'') for k in ['race_id','split']+FEATURES} for r in records])
    write_csv(PROCESSED/'outcomes.csv', [{k:r.get(k,'') for k in ['race_id','democratic_win','provisional_democratic_win','winner','result_status','result_source','certification_date','source_locator','outcome_final_verified']} for r in records])
    summary = {'rows': len(records), 'by_split': dict(collections.Counter(r['split'] for r in records)),
               'by_year': dict(collections.Counter(r['election_year'] for r in records)),
               'feature_complete': sum(r['feature_complete'] for r in records), 'matched_test_ready': sum(r['matched_test_ready'] for r in records),
               'test_official_sources_checked': sum(r['official_source_checked'] for r in records if r['split']=='test'),
               'test_final_outcomes': sum(r['outcome_final_verified'] for r in records if r['split']=='test'),
               'test_outcomes_pending': [r['state'] for r in records if r['split']=='test' and not r['outcome_final_verified']],
               'core_feature_missingness': {k:sum(r.get(k,'')=='' for r in records) for k in DESIGN['features']},
               'missingness': {k:sum(r.get(k,'')=='' for r in records) for k in dict.fromkeys(k for r in records for k in r)},
               'excluded_races':len({r['race_id'] for r in exclusions}), 'exclusion_reasons':dict(collections.Counter(r['reason'] for r in exclusions))}
    (ROOT/'outputs/dataset_audit.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary, indent=2))

if __name__ == '__main__':
    main()
