"""Check data invariants without estimating or evaluating any forecasting model."""
import argparse
from collections import Counter
from datetime import datetime
import hashlib
import json
from pathlib import Path
from transform import ROOT, DESIGN, FEATURES, read_csv, cutoff_for, normalize

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--require-final-test',action='store_true')
    args=parser.parse_args()
    rows=read_csv(ROOT/'data/processed/master.csv')
    excluded=read_csv(ROOT/'data/processed/race_exclusions.csv')
    market=read_csv(ROOT/'data/processed/market_audit.csv')
    features=read_csv(ROOT/'data/processed/features.csv')
    checks=[]
    def check(name, condition):
        if not condition: raise AssertionError(name)
        checks.append(name)
    ids={r['race_id'] for r in rows}
    check('unique race identifiers',len(ids)==len(rows))
    check('eligible and excluded races disjoint',not ids & {r['race_id'] for r in excluded})
    check('all inventoried contests accounted for',len(ids)+len({r['race_id'] for r in excluded})==315)
    check('chronological split matches frozen design',all(int(r['election_year']) in DESIGN['splits'][r['split']] for r in rows))
    check('all six predictors observed',all(r[f]!='' for r in rows for f in DESIGN['features']))
    check('binary predictors and mutually exclusive incumbent parties',all(
        all(r[f] in ['0','1'] for f in ['democratic_incumbent_running','republican_incumbent_running','president_democrat','is_midterm'])
        and int(r['democratic_incumbent_running'])+int(r['republican_incumbent_running'])<=1 for r in rows))
    check('prior presidential election precedes cutoff',all(int(r['previous_presidential_year'])<int(r['election_year']) and r['presidential_result_known_by']<r['forecast_cutoff'][:10] for r in rows))
    check('presidential margin in percentage points',all(-100<=float(r['previous_presidential_margin'])<=100 for r in rows))
    check('historical and test cutoffs use the same local rule',all(datetime.fromisoformat(r['forecast_cutoff'])==cutoff_for(int(r['election_year'])) for r in rows))
    check('unemployment releases precede each forecast',all(r['unemployment_release_date']<r['forecast_cutoff'][:10] and r['unemployment_vintage']=='archived_pre_cutoff_release' for r in rows))
    check('unemployment changes reconcile within vintage',all(abs(float(r['unemployment_rate'])-float(r['unemployment_rate_previous_year'])-float(r['unemployment_rate_change']))<1e-8 for r in rows))
    check('interaction is recorded without feature selection',all(int(r['president_democrat_x_midterm'])==int(r['president_democrat'])*int(r['is_midterm']) for r in rows))
    check('model input file contains only identifiers and approved features',set(features[0])==set(['race_id','split']+FEATURES) and len(features)==len(rows))
    check('all historical binary outcomes present',all(r['democratic_win'] in ['0','1'] for r in rows if r['split']!='test'))
    historical_checks=read_csv(ROOT/'data/manual/historical_outcome_checks.csv')
    check('all five historical provisional flags cross-checked',len(historical_checks)==5 and all(
        next(r for r in rows if r['state']==c['state'] and r['election_year']==c['election_year'])['democratic_win']==c['democratic_win'] for c in historical_checks))
    test=[r for r in rows if r['split']=='test']
    check('all eligible test contracts match party nominee outcome',all(r['market_match_status']=='compatible' and r['market_probability']!='' for r in test))
    check('market probabilities bounded and observed before cutoff',all(0<=float(r['market_probability'])<=1 and 0<=(datetime.fromisoformat(r['forecast_cutoff'])-datetime.fromisoformat(r['market_timestamp'])).total_seconds()<=86400 for r in test))
    check('no final label inferred from provisional count',all(r['democratic_win']=='' for r in test if r['outcome_final_verified']=='0'))
    official={r['state']:r for r in read_csv(ROOT/'data/manual/official_2026.csv')}
    aliases={(r['state'],r['alias']):r['official_result_name'] for r in read_csv(ROOT/'data/manual/candidate_name_aliases.csv')}
    check('official major party candidates reconcile with modeled candidates',all(
        all(len(set(normalize(aliases.get((r['state'],r[k]),r[k])).split()) & set(normalize(official[r['state']][k]).split()))>=2 for k in ['democratic_candidate','republican_candidate']) for r in test if r['state'] in official))
    check('both major party vote counts positive where observed',all(int(r['democratic_votes'])>0 and int(r['republican_votes'])>0 for r in rows if r['democratic_votes']!=''))
    check('training and website remain disabled',not DESIGN['model_training_authorized'] and not DESIGN['website_development_authorized'])
    pending=[r['state'] for r in test if r['outcome_final_verified']=='0']
    result={'checks_passed':len(checks),'checks':checks,'rows':len(rows),'by_split':dict(Counter(r['split'] for r in rows)),
            'final_test_complete':not pending,'pending_final_test_states':pending,'model_trained':False,'website_started':False}
    (ROOT/'outputs/quality_checks.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))
    if args.require_final_test and pending: raise SystemExit(2)

if __name__=='__main__':main()
