"""Read-only feasibility probe; outputs are access evidence, not model inputs.
Run from any directory with Python 3; network access is required.
Warning: rerunning replaces its JSON evidence file with fresh API responses.
"""
import json,urllib.request,urllib.parse,pathlib,datetime
root=pathlib.Path(__file__).resolve().parent
def get(url):
 with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Academic data feasibility check'}),timeout=25) as r:return json.load(r)
e=get('https://gamma-api.polymarket.com/events?slug=alabama-senate-election-winner-154')[0]
ms=[m for m in e['markets'] if 'democrat' in m['question'].lower()]
if not ms:ms=[m for m in e['markets'] if '(D)' in m.get('groupItemTitle','')]
m=ms[0];token=json.loads(m['clobTokenIds'])[json.loads(m['outcomes']).index('Yes')]
u='https://clob.polymarket.com/prices-history?'+urllib.parse.urlencode({'market':token,'startTs':1793030400,'endTs':1793116800,'fidelity':1})
h=get(u)['history'];valid=[p for p in h if 1793030400<=p['t']<=1793116800]
r={'event_slug':e['slug'],'event_id':e['id'],'market':{k:m.get(k) for k in ['id','question','description','outcomes','clobTokenIds']},'history_url':u,'history_count':len(h),'valid_count':len(valid),'first_point':h[0] if h else None,'last_point':max(valid,key=lambda p:p['t']) if valid else None}
(root/'feasibility_alabama.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
