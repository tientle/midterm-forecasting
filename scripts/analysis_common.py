"""Shared historical-only data access and quiet, reproducible research plotting."""
import os
from transform import ROOT, DESIGN, read_csv, write_csv

os.environ.setdefault('MPLCONFIGDIR',str(ROOT/'.cache/matplotlib'))
os.environ.setdefault('XDG_CACHE_HOME',str(ROOT/'.cache'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

CORE=DESIGN['features']
INTERACTION='president_democrat_x_midterm'
DEM='#246a98';OTHER='#a74b37';INK='#263341';MUTED='#67727e'

def historical_data():
    # Filter by year BEFORE extracting outcomes. No 2026 result enters this file.
    columns=['race_id','state','election_year','split',*CORE,INTERACTION,'democratic_win']
    rows=[{k:r[k] for k in columns} for r in read_csv(ROOT/'data/processed/master.csv') if int(r['election_year'])<2026]
    write_csv(ROOT/'data/processed/historical_modeling.csv',rows,columns)
    frame=pd.DataFrame(rows)
    for col in ['election_year','democratic_win',*CORE,INTERACTION]:frame[col]=pd.to_numeric(frame[col],errors='raise')
    assert set(frame['split'])=={'train','validation'} and frame.election_year.max()==2024
    assert not frame[[*CORE,INTERACTION,'democratic_win']].isna().any().any()
    return frame

def style():
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,
       'axes.labelcolor':INK,'text.color':INK,'axes.titleweight':'bold','figure.facecolor':'white',
       'savefig.facecolor':'white','axes.grid':False,'svg.fonttype':'none','svg.hashsalt':'ids598-historical-research'})

def save_figure(fig,name):
    folder=ROOT/'outputs/figures';folder.mkdir(parents=True,exist_ok=True)
    fig.savefig(folder/f'{name}.png',dpi=180,bbox_inches='tight')
    fig.savefig(folder/f'{name}.svg',bbox_inches='tight',metadata={'Date':None})
    plt.close(fig)

def wilson(wins,n,z=1.96):
    p=wins/n;den=1+z*z/n
    center=(p+z*z/(2*n))/den
    half=z*np.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return center-half,center+half

def grouped_rates(frame,columns):
    table=frame.groupby(columns,observed=True).democratic_win.agg(['size','sum','mean']).reset_index()
    table=table.rename(columns={'size':'n','sum':'democratic_wins','mean':'democratic_win_rate'})
    intervals=[wilson(r.democratic_wins,r.n) for r in table.itertuples()]
    table['wilson_lower']=[x[0] for x in intervals];table['wilson_upper']=[x[1] for x in intervals]
    return table
