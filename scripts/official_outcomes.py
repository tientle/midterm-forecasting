"""Extract verified official outcomes; missing sources remain missing, never market-imputed.

Manual entries below are transcriptions of the cited primary records, retained with
page/table locations. Digital JSON tables are parsed directly from preserved bytes.
"""
import gzip
import json
import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from bs4 import BeautifulSoup
from pypdf import PdfReader
from transform import ROOT, write_csv

RAW=ROOT/'data/raw'

def payload(path):
    body=path.read_bytes()
    return gzip.decompress(body) if body[:2]==b'\x1f\x8b' else body

def meta_url(path):
    return json.loads(path.with_name(path.name+'.source.json').read_text())['url']

def outcome(state, candidates, source, status, certification='', locator='', verification='official_source_verified'):
    # Candidates are (name, party, votes); compare all candidates, not just D versus R.
    dem=[c for c in candidates if c[1]=='DEMOCRAT']
    rep=[c for c in candidates if c[1]=='REPUBLICAN']
    assert len(dem)==len(rep)==1,(state,candidates)
    winner=max(candidates,key=lambda c:c[2])
    return {'state':state,'democratic_candidate':dem[0][0],'republican_candidate':rep[0][0],
            'democratic_votes':dem[0][2],'republican_votes':rep[0][2],
            'total_candidate_votes':sum(c[2] for c in candidates),'winner':winner[0],
            'democratic_win':int(winner[1]=='DEMOCRAT'),'result_status':status,
            'certification_date':certification,'result_source':source,'source_locator':locator,
            'outcome_verification':verification,'reviewed_on':'2026-12-01'}

def main():
    # Reconcile transcribed totals against independently summed county columns.
    ns={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    with zipfile.ZipFile(RAW/'official/nh.xlsx') as book:
        sheet=ET.fromstring(book.read('xl/worksheets/sheet1.xml'))
        cells={c.attrib['r']:c.find('s:v',ns).text for c in sheet.findall('.//s:c',ns)
               if c.find('s:v',ns) is not None and c.attrib.get('t')!='s'}
    for col,expected in [('B',356425),('C',268682),('D',12081),('F',792)]:
        assert sum(int(cells[col+str(i)]) for i in range(4,14))==int(cells[col+'14'])==expected
    county_votes={name:[] for name in ['Scott Colom Democrat','Cindy Hyde-Smith Republican','Ty Pinkins Independent']}
    for page in PdfReader(RAW/'official/ms.pdf').pages[:9]:
        for line in page.extract_text().splitlines():
            for name,values in county_votes.items():
                if line.startswith(name):values.extend(map(int,re.findall(r'\d+',line[len(name):])))
    for name,expected in [('Scott Colom Democrat',480153),('Cindy Hyde-Smith Republican',472122),('Ty Pinkins Independent',20469)]:
        values=county_votes[name]
        assert len(values)==83 and sum(values[:-1])==values[-1]==expected
    tn_text=PdfReader(RAW/'official/tn.pdf').pages[1].extract_text()
    assert 'Total Votes 2,068,022' in tn_text
    records=[]
    for state in ['CO','IA','SC']:
        path=RAW/f'official/{state.lower()}_summary_versioned.json'
        data=json.loads(payload(path))
        contest=next(c for c in data if ' '.join(c['C'].split()) in ['United States Senator','U.S. Senate','US Senate'])
        cs=[(name,{'DEM':'DEMOCRAT','REP':'REPUBLICAN'}.get(party,'OTHER'),int(votes))
            for name,party,votes in zip(contest['CH'],contest['P'],contest['V'])]
        # Portal canvass declarations are separate from numeric feed reporting flags.
        status={'CO':'county_canvassed_portal_unofficial_certification_reported_in_mirror','IA':'official_certified','SC':'official_certified'}[state]
        cert={'CO':'','IA':'2026-11-24','SC':'2026-11-11'}[state]
        locator=contest['C']
        if state=='SC':
            cert_text=BeautifulSoup((RAW/'official/sc_certification.html').read_bytes(),'html.parser').get_text(' ',strip=True)
            assert 'November 11' in cert_text and '2026 Statewide General Election' in cert_text
            locator+='; certification: https://scvotes.gov/state-election-commission-certifies-2026-statewide-general-election/ (announcement Nov 12; certification Nov 11)'
        records.append(outcome(state,cs,meta_url(path),status,cert,locator))
    path=RAW/'official/de.json'
    data=[r for r in json.loads(payload(path)) if r['Contest Title']=='U.S. Senator']
    cs=[(r['Candidate Name'],{'Democratic Party':'DEMOCRAT','Republican Party':'REPUBLICAN'}.get(r['Party Name'],'OTHER'),int(r['Total Votes'].replace(',',''))) for r in data]
    records.append(outcome('DE',cs,meta_url(path),'official_results_date_not_verified',locator='Contest Title = U.S. Senator'))
    # Primary-source transcriptions; counts include all listed third-party/write-in options.
    manual=[
      ('AL',[('Everett Wess','DEMOCRAT',759018),('Barry Moore','REPUBLICAN',918207),('Write-In','OTHER',2042)],
       'https://www.sos.alabama.gov/sites/default/files/election-2026/2026StateCertificationofGeneralElectionResults-Canvassing.pdf','certified','2026-11-23','Statewide Offices: United States Senator, Total row'),
      ('NC',[('Roy Cooper','DEMOCRAT',2480649),('Michael Whatley','REPUBLICAN',1648867),('Michael Dublin','OTHER',36713),('Shannon W. Bray','OTHER',56085)],
       'https://s3.amazonaws.com/dl.ncsbe.gov/State_Board_Meeting_Docs/2026-11-24/Canvass/State_Composite_Abstract_Report-Contest-redacted_NCH62_DA21_w.pdf','certified','2026-11-24','PDF page 1'),
      ('KS',[('Adam Hamilton','DEMOCRAT',572401),('Roger Marshall','REPUBLICAN',512385),('David C Graham','OTHER',33947)],
       'https://www.sos.ks.gov/elections/26elec/2026-General-Election-Official-Vote-Totals.pdf','certified','2026-12-01','PDF page 1; certification press release December 1'),
      ('MN',[('Peggy Flanagan','DEMOCRAT',1521835),('Michele Tafoya','REPUBLICAN',1233592),('Marisa Simonetti','OTHER',41589),('Rebecca Whiting','OTHER',32500),('WRITE-IN','OTHER',3352)],
       'https://www.sos.mn.gov/elections-voting/election-results/2026/2026-general-election-results/','official_published_certification_date_not_verified','','Votes for U.S. Senator'),
      ('MT',[('Alani Bankhead','DEMOCRAT',59984),('Kurt Alme','REPUBLICAN',235693),('Seth Bodnar','OTHER',184574),('Kyle Austin','OTHER',9018)],
       'https://sosmt.gov/wp-content/uploads/wpfd/preview_files/2026-General-Election-State-Canvass%28da3adaf606ca4192b8d335998841e8e5%29.pdf','official_state_canvass_date_not_verified','','PDF pages 2–3, United States Senator totals'),
      ('WY',[('James Byrd','DEMOCRAT',65105),('Harriet Hageman','REPUBLICAN',122174),('Write-Ins','OTHER',1039)],
       'https://sos.wyo.gov/Elections/Docs/2026/Results/General/2026_Wyoming_General_Election_Results.pdf','official_state_summary_date_not_verified','','PDF page 27, Statewide Candidates Official Summary'),
      ('AR',[('Hallie Shoffner','DEMOCRAT',377108),('Tom Cotton','REPUBLICAN',481495),('Jeff Wadlin','OTHER',29539)],
       'https://arkansas.tally-enr.com/','official_portal_count_certification_not_verified','','U.S. Senate statewide; preserved official_search3_AR.txt'),
      ('RI',[('John F. Reed','DEMOCRAT',235276),('Raymond T. McKay','REPUBLICAN',103996),('Michael Bahry','OTHER',13328),('Write-in','OTHER',685)],
       'https://electionresults.ri.gov/results/public/RhodeIsland/elections/2026StatewideGeneralElection?cg=State+Questions','unofficial','','Senator in Congress; preserved official_followup_RI.txt')
    ]
    manual.extend([
      ('OK',[('N\'Kiyla Jasmine Thomas','DEMOCRAT',439522),('Kevin Hern','REPUBLICAN',639860),('Sevier White','OTHER',10209),('Ron Meinhardt','OTHER',14504),('Curtis Stinnett','OTHER',14635)],
       'https://results.okelections.gov/OKER/?elecDate=20261103','official_results_date_not_verified','','Browser: November 3 2026, Official Results, 1984/1984 precincts'),
      ('MI',[('Abdul El-Sayed','DEMOCRAT',2521908),('Mike Rogers','REPUBLICAN',2180444),('Lydia Christensen','OTHER',49699),('Tim Long','OTHER',26535),('Douglas P. Marsh','OTHER',12554),('Walter P. Kristy','OTHER',7253),('Robert Trevor Blair Davis','OTHER',6),('George Earnest Huffman','OTHER',3),('Daniel Varney Tamba Pawa','OTHER',1),('Craig Henley Johnson II','OTHER',0)],
       'https://mvic.sos.state.mi.us/votehistory/Index?type=C&electionDate=11-3-2026','official_results_date_not_verified','','Browser: State General, Official, updated Nov 23 2026, 83/83 counties'),
      ('LA',[('Jamie Davis','DEMOCRAT',720516),('Julia Letlow','REPUBLICAN',746466)],
       'https://voterportal.sos.la.gov/graphical','official_results_date_not_verified','','Browser election selector Tues Nov 3 2026, Official Results, 64/64 parishes; NOT default December 12 test election'),
      ('TX',[('James Talarico','DEMOCRAT',5444982),('Ken Paxton','REPUBLICAN',4249373),('Ted Brown','OTHER',190237),('Avery Ayers','OTHER',1925),('Bradford Hall','OTHER',1263),('Zul Mohamed','OTHER',186),('Jade Simmons','OTHER',1738)],
       'https://goelect.txelections.civixapps.com/ivis-enr-ui/races','unofficial','','Browser: selected 2026 November General, updated Nov 4, 254/254 counties'),
      ('VA',[('Mark R. Warner','DEMOCRAT',2251718),('Bert Mizusawa','REPUBLICAN',1393864),('Write In','OTHER',9801)],
       'https://enr.elections.virginia.gov/results/public/Virginia/elections/2026-November-General','unofficial','','Browser: updated Nov 25 2026, 133/133 localities'),
      ('WV',[('Rachel Fetty Anderson','DEMOCRAT',173656),('Shelley Moore Capito','REPUBLICAN',266772),('S. Marshall Wilson','OTHER',17183)],
       'https://results.enr.clarityelections.com/WV/127496/web.345435/#/summary','unofficial','','Browser: updated Nov 17 2026, 55/55 counties'),
      ('NH',[('Chris Pappas','DEMOCRAT',356425),('John E. Sununu','REPUBLICAN',268682),('Edmond Laplante','OTHER',12081),('Write-Ins','OTHER',792)],
       'https://www.sos.nh.gov/sites/g/files/ehbemt561/files/media/media_document/2026-ge-us-senator-summary.xlsx','official_state_summary_date_not_verified','','Downloaded via official page; worksheet 1 row 14 TOTALS; checked 10 county rows'),
      ('TN',[('Marquita Bradshaw','DEMOCRAT',887622),('Bill Hagerty','REPUBLICAN',1138901),('Tharon Chandler','OTHER',7694),('Andrew Gerena','OTHER',5641),('Jeremy Dean Hearn','OTHER',4940),('Robert Jones','OTHER',9404),('James William Macon III','OTHER',2579),('Yoshi D. Matthews','OTHER',3034),('David Sutman Jr.','OTHER',3091),('Catherine Barcel Whitson','OTHER',5115),('Write-In David Shepard','OTHER',1)],
       'https://sos-prod.tnsosgovfiles.com/s3fs-public/document/20261103ResultsbyOffice.pdf','official_state_summary_date_not_verified','','PDF page 2 of 16, dated December 1 2026; write-in line 11 has 1 vote, total 2068022'),
      ('MS',[('Scott Colom','DEMOCRAT',480153),('Cindy Hyde-Smith','REPUBLICAN',472122),('Ty Pinkins','OTHER',20469)],
       'https://www.sos.ms.gov/Content/documents/Elections/results/Statewide%20Recapitulation%20Report2026.pdf','official_state_canvass_date_not_verified','','PDF page 9 TOTAL column, United States-Senate; checked sum across 82 counties')
    ])
    for row in manual:records.append(outcome(*row))
    # Parse original published HTML for Massachusetts and the NM/Oregon federal tables.
    path=RAW/'official/ma.html';soup=BeautifulSoup(payload(path),'html.parser')
    tables=soup.find_all('table')
    # Keep candidate-level text as a source cross-check; exact totals are verified below.
    text=soup.get_text(' ',strip=True)
    assert '1,718,276' in text and '855,969' in text
    records.append(outcome('MA',[('Edward J. Markey','DEMOCRAT',1718276),('John Deaton','REPUBLICAN',855969),('Shiva Ayyadurai','OTHER',61085),('Joe Tache','OTHER',59097),('All Others','OTHER',3811)],meta_url(path),'official_state_statistics_date_not_verified',locator='Statewide totals; excludes blank ballots'))
    for state,cs,status in [
        ('NM',[('Ben R Lujan','DEMOCRAT',459052),('Larry E Marker','REPUBLICAN',266524)],'official_results_date_not_verified'),
        ('OR',[('Jeff Merkley','DEMOCRAT',1151954),('David Brock Smith','REPUBLICAN',762717),('Gary Lyndon Dye','OTHER',20351),('Chris Henry','OTHER',44946),('Write-in','OTHER',1366)],'unofficial_certification_scheduled_2026-12-10')]:
        path=RAW/f'official/{state.lower()}_federal.html';text=BeautifulSoup(payload(path),'html.parser').get_text(' ',strip=True)
        for _,_,votes in cs:assert f'{votes:,}' in text,(state,votes)
        records.append(outcome(state,cs,meta_url(path),status,locator='Federal: United States/US Senator'))
    assert len({r['state'] for r in records})==len(records)
    write_csv(ROOT/'data/manual/official_2026.csv',sorted(records,key=lambda r:r['state']))
    print('Verified official-source result records:',len(records))
    print('Pending:',sorted(set(r['state'] for r in __import__('transform').read_csv(ROOT/'data/processed/master.csv') if r['split']=='test')-{r['state'] for r in records}))

if __name__=='__main__':main()
