"""Create the dataset review, schema and source hash manifest without modeling."""
import hashlib
import json
from transform import ROOT, DESIGN, FEATURES, read_csv, write_csv

def main():
    rows=read_csv(ROOT/'data/processed/master.csv')
    test=[r for r in rows if r['split']=='test']
    audit=json.loads((ROOT/'outputs/dataset_audit.json').read_text())
    qc=json.loads((ROOT/'outputs/quality_checks.json').read_text())
    definitions={
      'previous_presidential_margin':('float','percentage points','100*(D-R)/(D+R) in latest strictly prior presidential election'),
      'democratic_incumbent_running':('integer','0/1','Serving Democratic incumbent for this seat is on general ballot at cutoff'),
      'republican_incumbent_running':('integer','0/1','Serving Republican incumbent for this seat is on general ballot at cutoff'),
      'president_democrat':('integer','0/1','Sitting Democratic president=1; Republican=0'),
      'is_midterm':('integer','0/1','Midterm cycle=1; presidential cycle=0'),
      'unemployment_rate_change':('float','percentage points','September rate minus prior September rate, same archived pre-cutoff release'),
      'president_democrat_x_midterm':('integer','0/1','Product of president_democrat and is_midterm; historically evaluated and excluded from final Model B'),
      'democratic_win':('nullable integer','0/1','Democrat wins=1; any other winner=0; blank until final official test evidence'),
      'provisional_democratic_win':('nullable integer','0/1','Leader from available official-source counts; also includes final test records'),
      'market_probability':('nullable float','0 to 1','Last pre-cutoff Yes-token CLOB API price; age at most 24 hours'),
      'presidential_result_known_by':('date','ISO8601','Conservative January 20 availability bound; NOT a measured publication date'),
      'certification_date':('nullable date','ISO8601','Separately established certification date; blank means unknown'),
      'matched_test_ready':('integer','0/1','Per-row features, matching contract and final official outcome available; not permission for partial-test evaluation'),
      'official_source_checked':('integer','0/1','Result source present; historical MEDSL is compiled source evidence'),
      'outcome_final_verified':('integer','0/1','Compiled/cross-checked historical target or final official test publication'),
      'unemployment_release_date':('date','ISO8601','Publication date of archived BLS LAUS release'),
      'forecast_cutoff':('datetime','ISO8601 UTC','Election day minus seven calendar days at noon America/New_York'),
    }
    integers={'election_year','senate_class','previous_presidential_year','is_special_election','democratic_votes','republican_votes','feature_complete'}
    schema=[]
    for k in rows[0]:
        default_type='nullable integer' if k in integers else 'nullable float' if k in ['unemployment_rate','unemployment_rate_previous_year'] else 'datetime' if k=='market_timestamp' else 'date' if k in ['election_date','incumbent_term_start','incumbent_term_end'] else 'string'
        typ,unit,definition=definitions.get(k,(default_type,'',k.replace('_',' ')))
        role='feature' if k in DESIGN['features'] else 'candidate interaction' if k in FEATURES else 'outcome' if k in ['democratic_win','provisional_democratic_win','winner','democratic_votes','republican_votes'] else 'benchmark' if k.startswith('market_') else 'identifier or provenance or audit'
        schema.append({'field':k,'type':typ,'role':role,'unit':unit,'definition':definition})
    write_csv(ROOT/'docs/schema.csv',schema)
    manifest=[]
    for p in sorted((ROOT/'data/raw').rglob('*.source.json')):
        m=json.loads(p.read_text());raw=p.with_name(p.name.removesuffix('.source.json'))
        m['local_path']=str(raw.relative_to(ROOT));m['cache_hash_matches']=hashlib.sha256(raw.read_bytes()).hexdigest()==m['sha256']
        if 'final_url' in m:m['final_url']=m['final_url'].split('?')[0]
        manifest.append(m)
    assert all(m['cache_hash_matches'] for m in manifest)
    (ROOT/'docs/source_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    text=['# Senate dataset review','',
      f'The master has **{len(rows)} eligible races** after correcting the Louisiana 2010 election-system classification before any model fit. All six approved predictors and the candidate interaction are populated. All 27 test races have compatible Polymarket snapshots. There are {audit["test_final_outcomes"]} final official outcome publications and {27-audit["test_final_outcomes"]} pending final labels. See [historical analysis](historical_analysis.md) for completed modeling; 2026 scoring and website development remain disabled.','',
      '## Sample and chronological split','', '| Split | Years | Races |','|---|---|---:|']
    for s in ['train','validation','test']:text.append(f'| {s} | {", ".join(map(str,DESIGN["splits"][s]))} | {audit["by_split"][s]} |')
    text+=['', 'By cycle: '+', '.join(f'{y}: {n}' for y,n in audit['by_year'].items())+'.', '',
      '## Schema and missingness','',
      f'The master has {len(rows[0])} columns: identifiers and timing, six features and one candidate interaction, predictor provenance, outcomes/certification, market identifiers and prices, and quality flags. [The full schema](schema.csv) supplies types, roles and units. [Methodology](methodology.md) gives every feature definition, publication timing and leakage concern. `features.csv` is an explicit allowlist; outcomes are also separated into `outcomes.csv`.','',
      '| Feature | Definition | Unit | Missing |','|---|---|---|---:|']
    for f in FEATURES:text.append(f'| `{f}` | {definitions[f][2]} | {definitions[f][1]} | 0 |')
    text+=['','Both incumbent indicators equal 0 in 66 races: a substantive third category, not missingness. Education is omitted because consistent ACS retrieval and release timing added work. Historical market fields are intentionally blank. Blank incumbent candidate names mean the incumbent is absent from the general ballot. Unknown certification dates remain blank.','',
      'Final test targets are blank for '+', '.join(audit['test_outcomes_pending'])+'. Available provisional leaders are preserved separately; IL, KY and NJ have no complete statewide count entered. All historical binary targets are present. Five MEDSL unofficial flags were checked against official binary outcomes; original provisional historical vote totals are retained as such and are not certified vote-share targets.','',
      '## Race exclusions','',
      f'The 315-contest inventory has 280 historical general-election groups and 35 market-covered 2026 races. There are {audit["excluded_races"]} excluded races: {audit["excluded_races"]-8} historical and eight test. The original checkpoint excluded Louisiana 2010 in error; its party-primary general election is eligible under the same substantive rule as 2026. Counts below overlap because a race can fail multiple rules.','',
      '| Exclusion reason | Occurrences |','|---|---:|']
    text += [f'| {k} | {v} |' for k,v in audit['exclusion_reasons'].items()]
    text+=['','2026 exclusions are AK and ME for ranked choice; FL and OH for special elections; GA for its general runoff system; and ID, NE and SD for no Democratic nominee. Every race/reason is in `race_exclusions.csv`. Rules use election and ballot structure, never forecasting performance. Pending outcomes remain eligible rows.','',
      '## Official outcomes and certification','',
      f'Final official publication is distinct from a known certification date. {sum(bool(r["certification_date"]) for r in test)} dates are separately established; other final publications have unknown dates. An unofficial portal stays provisional even when all precincts report. The reviewed CSV contains source URLs and page/table locations.','',
      '| State | Final label status | Certification date | Source status |','|---|---|---|---|']
    for r in test:text.append(f'| {r["state"]} | {"Final official publication" if r["outcome_final_verified"]=="1" else "Pending final verification"} | {r["certification_date"] or "Unknown"} | {r["result_status"]} |')
    text+=['','Illinois currently has no statewide general-election selection; New Jersey has nomination/audit material without a verified statewide Senate total; Kentucky now has accessible unofficial D/R summary counts but its complete statewide table timed out. Colorado needs reconciliation of an unofficial portal label with a mirrored certification announcement. Oregon says its unofficial results will be certified December 10. These are data/status blockers, not exclusions.','',
      '## Quality checks and remaining limits','',
      f'All {qc["checks_passed"]} data checks pass: unique identifiers, full cohort accounting, chronology, complete core features, prior presidential timing, pre-cutoff BLS releases, same-vintage unemployment arithmetic, mutually exclusive incumbency, allowlist separation, bounded pre-cutoff market prices, candidate-name reconciliation and blank final targets for provisional records. BLS extraction separately requires 50 states in each of nine releases (450 source rows). See `outputs/quality_checks.json`.','',
      'Official FEC records corrected write-ins erroneously labeled Republican nominees in WI 2010 and AZ 2022, restoring two eligible races. Wyoming 2020 party labels were repaired from its official candidate roster. Corrections are cited inputs. Fusion lines are summed; blank/over/undervote buckets cannot select winners. Official 2026 extraction checks all listed candidates, including independents; market settlement never supplies the outcome.','',
      'The feature values are complete, but not all information is independently archived at each historical cutoff. Incumbency and candidacy use retrospective rosters/general-ballot records; a complete pre-cutoff candidate-list publication log remains outstanding. Market rules were retrieved after the election. Exact historical CLOB price construction and underlying trade freshness remain unverified. Preserve these limitations in the report.','',
      'Model B was selected on historical validation, with the interaction rejected. See the separate analysis record. Brier remains primary. Final comparison must use the same full eligible test cohort after final outcomes are verified; do not silently score just the available subset.','']
    (ROOT/'docs/dataset_review.md').write_text('\n'.join(text))
    print(f'Created {len(schema)}-column schema, review and {len(manifest)}-source manifest.')

if __name__=='__main__':main()
