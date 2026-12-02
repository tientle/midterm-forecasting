"""Read-only feasibility probe; outputs are access evidence, not model inputs.
Run from any directory with Python 3; network access is required.
Warning: rerunning replaces its JSON evidence file with fresh API responses.
"""
import json,urllib.request,urllib.parse,csv,io,concurrent.futures,datetime,pathlib
out=pathlib.Path(__file__).resolve().parent / 'feasibility_followup.json'
urls={
'senate_data':'https://dataverse.harvard.edu/api/access/datafile/13887039?format=original',
'senate_codebook':'https://dataverse.harvard.edu/api/access/datafile/6708560',
'pres_metadata':'https://dataverse.harvard.edu/api/datasets/:persistentId/?persistentId=doi:10.7910/DVN/42MVDX',
'kalshi_candles':'https://external-api.kalshi.com/trade-api/v2/series/SENATENC/markets/SENATENC-26-D/candlesticks?start_ts=1793030400&end_ts=1793116800&period_interval=1',
'poly_alabama_search':'https://gamma-api.polymarket.com/public-search?q=Alabama%20Senate&keep_closed_markets=1&limit_per_type=10',
'poly_alaska':'https://gamma-api.polymarket.com/events?slug=alaska-senate-election-winner',
'fred_csv':'https://fred.stlouisfed.org/graph/fredgraph.csv?id=NCUR&cosd=2025-09-01&coed=2026-09-30',
'bls_september':'https://www.bls.gov/news.release/archives/laus_10202026.htm',
'bea_regional':'https://apps.bea.gov/regional/zip/SARPI.zip'}
def get(k,u):
 try:
  with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Academic data feasibility check'}),timeout=25) as r:raw=r.read();typ=r.headers.get('Content-Type','')
  try:d=json.loads(raw)
  except Exception:
   d={'bytes':len(raw),'content_type':typ}
   if 'zip' not in typ:d['text']=raw.decode(errors='replace')
  if k=='senate_data':
   s=raw.decode('utf-8-sig');rows=list(csv.DictReader(io.StringIO(s),delimiter='\t' if '\t' in s.splitlines()[0] else ',')); subset=[r for r in rows if 2010<=int(r['year'])<=2024];d={'columns':list(rows[0]),'candidate_rows':len(rows),'years':sorted(set(r['year'] for r in rows)),'race_counts':{},'sample':rows[:3]}
   for y in range(2010,2025,2):
    rr=[r for r in subset if int(r['year'])==y and r.get('stage','').lower()=='gen'];d['race_counts'][str(y)]=len(set((r['state_po'],r.get('district'),r.get('special')) for r in rr))
   d['stage_counts']={s:sum(r['stage']==s for r in subset) for s in set(r['stage'] for r in subset)}
  return k,{'url':u,'data':d}
 except Exception as e:return k,{'url':u,'error':str(e)}
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:results=dict(ex.map(lambda kv:get(*kv),urls.items()))
a=results.get('poly_alaska',{}).get('data',[])
if a:
 m=next(m for m in a[0]['markets'] if 'Mary Peltola' in m['question']);token=json.loads(m['clobTokenIds'])[0];k,v=get('poly_alaska_history','https://clob.polymarket.com/prices-history?'+urllib.parse.urlencode({'market':token,'startTs':1793030400,'endTs':1793116800,'fidelity':1}));v['market']={key:m.get(key) for key in ['id','question','description','clobTokenIds','outcomes']};results[k]=v
out.write_text(json.dumps(results,indent=2)+'\n')
for k,v in results.items():
 d=v.get('data');
 if k=='kalshi_candles' and isinstance(d,dict):print(k,'keys',list(d),'count',len(d.get('candlesticks',[])),'last',d.get('candlesticks',[])[-1:])
 elif k=='pres_metadata' and isinstance(d,dict):
  ver=d.get('data',{}).get('latestVersion',{});print(k,'version',ver.get('versionNumber'),'files',[(f['dataFile']['id'],f['dataFile']['filename']) for f in ver.get('files',[])])
 elif k=='poly_alabama_search' and isinstance(d,dict):print(k,[(e.get('id'),e.get('slug'),e.get('title')) for e in d.get('events',[])])
 elif k=='poly_alaska_history' and isinstance(d,dict):print(k,'count',len(d.get('history',[])),'last',d.get('history',[])[-1:])
 elif k!='poly_alaska':print(k,v.get('error') or str(d)[:3500])
