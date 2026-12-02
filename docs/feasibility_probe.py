"""Read-only feasibility probe; outputs are access evidence, not model inputs.
Run from any directory with Python 3; network access is required.
Warning: rerunning replaces its JSON evidence file with fresh API responses.
"""
import urllib.request, urllib.parse, json, concurrent.futures, datetime, pathlib
OUT=pathlib.Path(__file__).resolve().parent / 'feasibility_checks.json'
cutoff=int(datetime.datetime(2026,10,27,16,tzinfo=datetime.timezone.utc).timestamp())
def fetch(url):
 try:
  req=urllib.request.Request(url,headers={'User-Agent':'Academic data feasibility check'})
  with urllib.request.urlopen(req,timeout=25) as r:
   raw=r.read(); typ=r.headers.get('Content-Type','')
  try:d=json.loads(raw)
  except Exception:d={'content_type':typ,'bytes':len(raw),'sample':raw[:120].decode(errors='replace')}
  return {'url':url,'data':d}
 except Exception as e:return {'url':url,'error':str(e)}
def poly(state):
 slug=state+'-senate-election-winner'
 r=fetch('https://gamma-api.polymarket.com/events?'+urllib.parse.urlencode({'slug':slug}))
 events=r.get('data',[])
 if not isinstance(events,list) or not events:return {'state':state,'discovery':r}
 e=events[0]; ms=[m for m in e.get('markets',[]) if 'democrat' in m.get('question','').lower()]
 if not ms:return {'state':state,'event_id':e['id'],'questions':[m.get('question') for m in e.get('markets',[])]}
 m=ms[0]; toks=json.loads(m.get('clobTokenIds','[]')); outcomes=json.loads(m.get('outcomes','[]'))
 token=toks[outcomes.index('Yes')]
 h=fetch('https://clob.polymarket.com/prices-history?'+urllib.parse.urlencode({'market':token,'startTs':cutoff-86400,'endTs':cutoff,'fidelity':1}))
 pts=h.get('data',{}).get('history',[]); valid=[p for p in pts if cutoff-86400<=p['t']<=cutoff and 0<=p['p']<=1]
 return {'state':state,'event_id':e['id'],'market_id':m['id'],'question':m['question'],'slug':m['slug'],'description':m.get('description'),'condition_id':m.get('conditionId'),'yes_token_id':token,'outcomes':outcomes,'closed':m.get('closed'),'resolution_status':m.get('umaResolutionStatus'),'discovery_url':r['url'],'history_url':h['url'],'history_error':h.get('error'),'history_count':len(pts),'valid_count':len(valid),'first_point':pts[0] if pts else None,'last_point':max(valid,key=lambda p:p['t']) if valid else None,'history_response':h.get('data')}
states='alabama alaska arkansas colorado delaware georgia idaho illinois iowa kansas kentucky louisiana maine massachusetts michigan minnesota mississippi montana nebraska new-hampshire new-jersey new-mexico north-carolina oklahoma oregon rhode-island south-carolina south-dakota tennessee texas virginia west-virginia wyoming florida ohio'.split()
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:pr=list(ex.map(poly,states))
urls={
'kalshi_elections_series':'https://external-api.kalshi.com/trade-api/v2/series?category=Elections',
'kalshi_nc':'https://external-api.kalshi.com/trade-api/v2/markets?series_ticker=SENATENC&limit=100',
'kalshi_nc_kx':'https://external-api.kalshi.com/trade-api/v2/markets?series_ticker=KXSENATENC&limit=100',
'census_2024_education':'https://api.census.gov/data/2024/acs/acs1?get=NAME,B15003_001E,B15003_022E,B15003_023E,B15003_024E,B15003_025E&for=state:*',
'fred_nc_unemployment':'https://fred.stlouisfed.org/graph/?g=0&cosd=2025-09-01&coed=2026-09-30&id=NCUR',
'fec_2024':'https://www.fec.gov/resources/cms-content/documents/federalelections2024.pdf',
'fec_2022':'https://www.fec.gov/resources/cms-content/documents/federalelections2022.xlsx',
'senate_metadata':'https://dataverse.harvard.edu/api/datasets/:persistentId/?persistentId=doi:10.7910/DVN/PEJ5QU',
'kalshi_cutoff':'https://external-api.kalshi.com/trade-api/v2/historical/cutoff'}
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:other=dict(zip(urls,ex.map(fetch,urls.values())))
result={'assessment_date':'2026-12-01','cutoff_utc':'2026-10-27T16:00:00Z','max_staleness_hours':24,'polymarket':pr,'other':other}
OUT.write_text(json.dumps(result,indent=2)+'\n')
for p in pr:print(p['state'],p.get('market_id'),p.get('valid_count'),p.get('last_point'),p.get('history_error'),p.get('questions',[]))
for k,v in other.items():
 d=v.get('data');print(k,v.get('error') or (json.dumps(d)[:1000] if k!='kalshi_elections_series' else json.dumps([{'ticker':s.get('ticker'),'title':s.get('title')} for s in d.get('series',[]) if 'senate' in s.get('title','').lower()])))
print('Evidence saved:',OUT)
