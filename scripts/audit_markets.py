"""Review outcome equivalence and extract pre-cutoff prices, never settlement values."""
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
from transform import ROOT, read_csv, write_csv, normalize, structural_exclusions


def main():
    lookup={r['state'].lower().replace(' ','-'):r['state_po'] for r in read_csv(ROOT/'data/raw/president.csv')}
    inventory={r['state']:r for r in read_csv(ROOT/'docs/market_coverage.csv')}
    reviews,nominees=[],[]
    for path in sorted((ROOT/'data/raw/markets').glob('*_event.json')):
        slug=path.stem.removesuffix('_event')
        state=lookup[slug]
        event=json.loads(path.read_text())[0]
        target_id=inventory[slug]['market_id']
        market=next(m for m in event['markets'] if m['id']==target_id)
        rules=market['description']
        party_target='Will the Democrats win' in market['question']
        checks={
            'correct_state': slug.replace('-',' ') in market['question'].lower() and slug.replace('-',' ') in rules.lower(),
            'correct_office': 'senate' in market['question'].lower(),
            'winner_not_seat_control': 'resolve according to the winner' in rules,
            'nominee_defines_party': 'nominee of the party in question' in rules,
            'independents_explicitly_excluded': 'independents will not be encompassed' in rules,
            'replacement_nominee_policy': 'replacement nominee of the party' in rules,
            'resolution_policy_present': 'official certification' in rules,
            'correct_election_year': '2026' in rules,
        }
        outcomes=json.loads(market['outcomes'])
        token=json.loads(market['clobTokenIds'])[outcomes.index('Yes')]
        assert token in inventory[slug]['history_url']
        pts=json.loads((ROOT/f'data/raw/markets/{slug}_history.json').read_text())['history']
        cutoff=datetime(2026,10,27,16,tzinfo=timezone.utc).timestamp()
        valid=[p for p in pts if cutoff-86400<=p['t']<=cutoff and 0<=p['p']<=1]
        if not valid:
            raise ValueError(f'No in-window observation: {state}')
        p=max(valid,key=lambda p:p['t'])
        reasons=structural_exclusions(state,2026,state in ['FL','OH'])
        if state in ['ID','SD','NE']:
            reasons.append('no_democratic_nominee')
        compatible=party_target and all(checks.values())
        row={'state':state,'market_id':market['id'],'event_id':event['id'],'event_slug':event['slug'],
             'question':market['question'],'contract_type':'party_nominee_winner' if party_target else 'candidate_winner',
             'market_token_id':token,'market_probability':p['p'],'market_timestamp':datetime.fromtimestamp(p['t'],timezone.utc).isoformat(),
             'market_observation_age_seconds':int(cutoff-p['t']),
             'market_price_type':'CLOB historical API price; midpoint/last-trade construction unspecified',
             'market_match_status':'compatible' if compatible else 'requires_candidate_mapping',
             'eligibility_status':'excluded' if reasons else 'structurally_eligible', 'exclusion_reasons':';'.join(reasons),
             'rules_sha256':hashlib.sha256(rules.encode()).hexdigest(),
             'rules_source_url':'https://gamma-api.polymarket.com/events?slug='+event['slug'],
             'rules_retrieved_at':json.loads(path.with_name(path.name+'.source.json').read_text())['retrieved_at'],
             **{k:int(v) for k,v in checks.items()}}
        reviews.append(row)
        for m in event['markets']:
            title=m.get('groupItemTitle','').strip()
            match=re.search(r'^(.*?)\s*\(([DRI])\)\s*$',title)
            if match:
                name=re.sub(r'^(Sen\.|Senator)\s+','',match[1]).strip()
                party={'D':'DEMOCRAT','R':'REPUBLICAN','I':'OTHER'}[match[2]]
                nominees.append({'state':state,'candidate':name,'party':party,'nomination_source':row['rules_source_url'],
                                 'candidate_list_status':'market metadata; official ballot/outcome cross-check required'})
        if state=='DE':
            for name,party in [('Chris Coons','DEMOCRAT'),('Michael "Dr. Mike" Katz','REPUBLICAN')]:
                nominees.append({'state':state,'candidate':name,'party':party,
                                 'nomination_source':'https://elections.delaware.gov/candidates/candidatelist/genl_fcddt_2026.html',
                                 'candidate_list_status':'official ballot cross-check required'})
    write_csv(ROOT/'data/processed/market_audit.csv',reviews)
    write_csv(ROOT/'data/manual/nominees_2026.csv',nominees)
    print('Market audit:',len(reviews),'contracts;',sum(r['market_match_status']=='compatible' for r in reviews),'party-target matches;',sum(r['eligibility_status']=='structurally_eligible' for r in reviews),'eligible races.')
    print('Excluded:',[(r['state'],r['exclusion_reasons']) for r in reviews if r['eligibility_status']=='excluded'])

if __name__=='__main__':main()
