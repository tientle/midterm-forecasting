"""Fit three historical specifications, select B/C, refit and freeze predictions.

This script cannot access 2026 outcomes: historical_data() exports years <2026,
and future inputs come solely from the frozen feature-only cohort. No test metric
function is called. JSON coefficient exports avoid opaque serialized estimators.
"""
import hashlib
import json
import warnings
import sklearn
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss,accuracy_score,brier_score_loss
from sklearn.preprocessing import StandardScaler
from analysis_common import *

PLAN=json.loads((ROOT/'config/modeling_plan.json').read_text())
SPECS={'A':['previous_presidential_margin'],'B':CORE,'C':[*CORE,INTERACTION]}

def fit_preprocessor(train,features):
    continuous=[f for f in features if f in PLAN['continuous_standardization']]
    scaler=StandardScaler().fit(train[continuous])
    assert scaler.n_samples_seen_==182
    return continuous,scaler

def transform(frame,features,preprocessor):
    continuous,scaler=preprocessor
    result=frame[features].astype(float).copy()
    result.loc[:,continuous]=scaler.transform(result[continuous])
    return result.to_numpy(dtype=float)

def estimator(name):
    return LogisticRegression(C=np.inf if name=='A' else PLAN['regularization_C'],l1_ratio=0,
       solver=PLAN['solver'],max_iter=PLAN['max_iter'],tol=PLAN['tol'],class_weight=None,random_state=598)

def metrics(y,p):
    # Every invocation must be supplied a historical data frame by its caller.
    return {'brier':float(brier_score_loss(y,p,scale_by_half=True)),
            'log_loss':float(log_loss(y,p,labels=[0,1])),
            'accuracy':float(accuracy_score(y,p>=PLAN['threshold']))}

def export_model(model,features,preprocessor,n,years):
    continuous,scaler=preprocessor
    mean={f:float(v) for f,v in zip(continuous,scaler.mean_)}
    scale={f:float(v) for f,v in zip(continuous,scaler.scale_)}
    raw={f:float(w/scale.get(f,1)) for f,w in zip(features,model.coef_[0])}
    intercept=float(model.intercept_[0]-sum(raw[f]*mean[f] for f in continuous))
    return {'features':features,'raw_intercept':intercept,'raw_coefficients':raw,
      'training_sample_size':n,'coefficient_fit_years':years,'scaler_fit_sample_size':int(scaler.n_samples_seen_),
      'scaler_fit_years':DESIGN['splits']['train'],'scaler_means':mean,'scaler_scales':scale,
      'optimization_iterations':int(model.n_iter_[0]),'regularization_C':'unpenalized' if np.isinf(model.C) else model.C}

def raw_predict(frame,export):
    z=export['raw_intercept']+sum(frame[f].to_numpy(dtype=float)*w for f,w in export['raw_coefficients'].items())
    return 1/(1+np.exp(-z))

def main():
    assert DESIGN['model_training_authorized'] and not PLAN['test_scoring_enabled']
    d=historical_data();train=d[d.split=='train'].copy();val=d[d.split=='validation'].copy()
    existing=ROOT/'outputs/models/frozen_model_specification.json'
    if existing.exists():
        frozen_check=json.loads(existing.read_text())
        assert frozen_check['plan']==PLAN,'Use an explicitly versioned revision for a changed modeling plan'
        assert frozen_check['historical_data_sha256']==hashlib.sha256((ROOT/'data/processed/historical_modeling.csv').read_bytes()).hexdigest(),'Historical inputs changed after freeze; version the revision explicitly'
    assert train.election_year.max()==2020 and set(val.election_year)=={2022,2024}
    folder=ROOT/'outputs/models';folder.mkdir(parents=True,exist_ok=True)
    pred_folder=ROOT/'outputs/predictions';pred_folder.mkdir(parents=True,exist_ok=True)
    metric_rows=[];fits={};exports={};preprocessors={}
    predictions=val[['race_id','state','election_year','democratic_win']].copy()
    warnings.simplefilter('error',ConvergenceWarning)
    for name,features in SPECS.items():
        prep=fit_preprocessor(train,features);preprocessors[name]=prep
        model=estimator(name).fit(transform(train,features,prep),train.democratic_win)
        fits[name]=model
        export=export_model(model,features,prep,len(train),DESIGN['splits']['train']);exports[name]=export
        for group,frame in [('train',train),('validation',val),('validation_2022',val[val.election_year==2022]),('validation_2024',val[val.election_year==2024])]:
            assert frame.election_year.max()<2026
            p=model.predict_proba(transform(frame,features,prep))[:,1]
            assert np.allclose(p,raw_predict(frame,export),atol=1e-12)
            metric_rows.append({'model':name,'split':group,'n':len(frame),**metrics(frame.democratic_win.to_numpy(),p)})
            if group=='validation':
                predictions[f'probability_{name}']=p
                predictions[f'squared_error_{name}']=(p-frame.democratic_win.to_numpy())**2
    write_csv(folder/'historical_metrics.csv',metric_rows)
    predictions.to_csv(pred_folder/'historical_validation_predictions.csv',index=False)
    (folder/'training_fits.json').write_text(json.dumps(exports,indent=2)+'\n')
    scores={(r['model'],r['split']):r['brier'] for r in metric_rows}
    improvement=scores['B','validation']-scores['C','validation']
    consistent=all(scores['C',f'validation_{y}']<=scores['B',f'validation_{y}']+1e-12 for y in [2022,2024])
    selected='C' if improvement>=PLAN['fundamentals_selection']['minimum_brier_improvement'] and consistent else 'B'
    decision={'selected_fundamentals':selected,'B_minus_C_validation_brier':improvement,'C_no_worse_in_both_cycles':consistent,
      'selection_rule':PLAN['fundamentals_selection'],'best_validation_model_overall':min('ABC',key=lambda m:scores[m,'validation']),
      'validation_n':len(val),'test_outcomes_accessed':False,'hyperparameter_search_performed':False}
    (folder/'historical_selection.json').write_text(json.dumps(decision,indent=2)+'\n')

    # Refit coefficients using all pre-2026 rows, but keep original training scalers.
    final={}
    for name in ['A',selected]:
        features=SPECS[name];prep=preprocessors[name]
        model=estimator(name).fit(transform(d,features,prep),d.democratic_win)
        final[name]=export_model(model,features,prep,len(d),sorted(d.election_year.unique().tolist()))
        assert prep[1].n_samples_seen_==len(train)
    historical_hash=hashlib.sha256((ROOT/'data/processed/historical_modeling.csv').read_bytes()).hexdigest()
    cohort=json.loads((ROOT/'config/test_cohort_2026.json').read_text())
    frozen={'status':'frozen_before_generating_2026_probabilities','selected_fundamentals':selected,'models':final,
      'plan':PLAN,'historical_data_sha256':historical_hash,'test_cohort_sha256':cohort['feature_rows_sha256'],
      'sklearn_version':sklearn.__version__,'numpy_version':np.__version__,
      'selection_used_2026_outcomes':False,'2026_metrics_calculated':False}
    frozen_path=folder/'frozen_model_specification.json'
    frozen_body=json.dumps(frozen,indent=2)+'\n'
    if frozen_path.exists() and frozen_path.read_text()!=frozen_body:
        raise ValueError('Frozen model differs: preserve this artifact and explicitly version any revised specification.')
    frozen_path.write_text(frozen_body)
    # The artifact is written before any test prediction is generated.
    frozen_hash=hashlib.sha256(frozen_path.read_bytes()).hexdigest()
    future=pd.DataFrame(cohort['rows'])
    assert len(future)==27 and not any('win' in f or 'market' in f for f in future.columns)
    p_a=raw_predict(future,final['A']);p_f=raw_predict(future,final[selected])
    assert np.isfinite(p_a).all() and np.isfinite(p_f).all()
    result=pd.DataFrame({'race_id':future.race_id,'model_A_probability':p_a,'fundamentals_probability':p_f,
       'fundamentals_specification':selected,'forecast_cutoff':'2026-10-27T16:00:00+00:00','frozen_model_sha256':frozen_hash})
    result.to_csv(pred_folder/'senate_2026_probabilities.csv',index=False)
    # Export raw-unit coefficients and useful, clearly specified contrasts.
    coefficients=[]
    for stage,models in [('train',exports),('refit_pre2026',final)]:
        for name,model in models.items():
            for f,beta in model['raw_coefficients'].items():
                delta=10 if f=='previous_presidential_margin' else 1
                coefficients.append({'stage':stage,'model':name,'feature':f,'raw_coefficient':beta,'contrast_units':delta,
                  'odds_ratio_for_contrast':float(np.exp(beta*delta)), 'causal_effect':False})
    write_csv(folder/'coefficients.csv',coefficients)
    style();fig,axes=plt.subplots(1,2,figsize=(11.2,4.3),layout='constrained')
    colors={'A':'#7b8792','B':DEM,'C':'#9c642e'}
    for name in 'ABC':
        axes[0].scatter(scores[name,'validation'],ord(name)-65,s=75,color=colors[name])
        axes[0].annotate(f'{scores[name,"validation"]:.4f}',(scores[name,'validation'],ord(name)-65),xytext=(8,0),textcoords='offset points',va='center')
        axes[1].plot([2022,2024],[scores[name,'validation_2022'],scores[name,'validation_2024']],marker='o',color=colors[name],label=f'Model {name}')
    axes[0].set(yticks=[0,1,2],yticklabels=['A · Partisan lean','B · Six fundamentals','C · Fundamentals + interaction'],xlabel='Mean Brier score (lower is better)',title='Pooled historical validation · n=59',ylim=(-.5,2.5))
    axes[0].invert_yaxis();lo=min(scores[n,'validation'] for n in 'ABC');hi=max(scores[n,'validation'] for n in 'ABC');axes[0].set_xlim(max(0,lo-.01),hi+.025)
    axes[1].set(xticks=[2022,2024],xlabel='Validation cycle',ylabel='Mean Brier score',title='Check both future historical cycles')
    axes[1].legend(frameon=False)
    fig.suptitle(f'Historical model development · selected fundamentals: Model {selected}',fontsize=13)
    fig.supxlabel('Fit on 2010–2020; evaluate on 2022–2024. Fixed L2 strength for B/C; no 2026 outcomes or metrics.',fontsize=9,color=MUTED)
    save_figure(fig,'05_historical_model_validation')
    print(json.dumps({'metrics':[r for r in metric_rows if r['split']!='train'],'selection':decision,'prediction_rows':len(result),'frozen_model_sha256':frozen_hash},indent=2))

if __name__=='__main__':main()
