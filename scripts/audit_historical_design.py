"""Audit historical eligibility and freeze the unchanged 2026 feature-only cohort.

No election outcomes or market prices enter the cohort freeze. Rules here are
independently restated to catch implementation errors in transform.py.
"""
import collections
from datetime import datetime
import hashlib
import json
from transform import ROOT, DESIGN, FEATURES, read_csv, write_csv, cutoff_for

def cohort_snapshot():
    rows=[r for r in read_csv(ROOT/'data/processed/features.csv') if r['split']=='test']
    rows=sorted(rows,key=lambda r:r['race_id'])
    body=json.dumps(rows,sort_keys=True,separators=(',',':'))
    return {'n':len(rows),'feature_rows_sha256':hashlib.sha256(body.encode()).hexdigest(),'rows':rows}

def main():
    frozen_path=ROOT/'config/test_cohort_2026.json'
    current=cohort_snapshot()
    if frozen_path.exists():
        assert json.loads(frozen_path.read_text())==current,'The frozen 2026 cohort or features changed'
    else:
        assert current['n']==27
        frozen_path.write_text(json.dumps(current,indent=2)+'\n')
    rows=read_csv(ROOT/'data/processed/master.csv')
    candidates=collections.defaultdict(list)
    for c in read_csv(ROOT/'data/processed/candidate_audit.csv'):candidates[c['race_id']].append(c)
    recorded=collections.defaultdict(set)
    for r in read_csv(ROOT/'data/processed/race_exclusions.csv'):recorded[r['race_id']].add(r['reason'])
    eligible={r['race_id'] for r in rows}
    manifest=[]
    for rid,cs in sorted(candidates.items()):
        state,year=rid.split('-')[:2];year=int(year)
        reasons=set()
        if rid.endswith('-special'):reasons.add('special_election')
        if state=='GA':reasons.add('general_runoff_system')
        # Louisiana federal elections used party primaries in 2008/2010;
        # the jungle system resumed in 2011, then Senate rules changed in 2026.
        if state=='LA' and 2011<=year<=2024:reasons.add('jungle_general_system')
        if (state=='ME' and year>=2018) or (state=='AK' and year>=2022):reasons.add('ranked_choice_system')
        if any(sum(c['party']==p for c in cs)!=1 for p in ['DEMOCRAT','REPUBLICAN']):reasons.add('requires_one_nominee_each_major_party')
        assert reasons==recorded[rid],(rid,reasons,recorded[rid])
        assert (not reasons)==(rid in eligible),rid
        manifest.append({'race_id':rid,'election_year':year,'eligible':int(not reasons),'reasons':';'.join(sorted(reasons))})
    write_csv(ROOT/'outputs/audit/race_eligibility_manifest.csv',manifest)
    counts=[]
    for year in sorted({r['election_year'] for r in manifest}):
        subset=[r for r in manifest if r['election_year']==year]
        counts.append({'election_year':year,'inventoried':len(subset),'excluded':sum(not r['eligible'] for r in subset),'eligible':sum(r['eligible'] for r in subset)})
    write_csv(ROOT/'outputs/audit/race_count_reconciliation.csv',counts)
    timing=[]
    for r in rows:
        if r['split']=='test':continue
        cutoff=datetime.fromisoformat(r['forecast_cutoff'])
        assert cutoff==cutoff_for(int(r['election_year']))
        assert int(r['previous_presidential_year'])<int(r['election_year'])
        assert r['presidential_result_known_by']<cutoff.date().isoformat()
        assert r['unemployment_release_date']<cutoff.date().isoformat()
        assert r['incumbent_term_start']<=cutoff.date().isoformat()<r['incumbent_term_end']
        timing.append({'race_id':r['race_id'],'cutoff':r['forecast_cutoff'],'previous_presidential_year':r['previous_presidential_year'],
          'presidential_known_by_bound':r['presidential_result_known_by'],'unemployment_release_date':r['unemployment_release_date'],
          'incumbent_term_contains_cutoff':1,'economic_vintage':'archived_before_cutoff',
          'candidate_incumbent_provenance':'retrospective term roster and general-ballot reconstruction; individual publication archive incomplete'})
    write_csv(ROOT/'outputs/audit/historical_information_cutoffs.csv',timing)
    result={'cohort_frozen':True,'n_test':27,'counts':counts,'eligibility_mismatches':0,'historical_timing_checks_passed':len(timing),
      'point_in_time_limit':'Candidate/party term records are retrospective. Cutoff logic verified; independent archived publication of every candidacy is not established.',
      'historical_correction':'LA-2010 restored before any model fitting: party-primary general election, FEC 2010 Senate PDF page 11. 2026 unchanged.'}
    (ROOT/'outputs/audit/design_audit.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
