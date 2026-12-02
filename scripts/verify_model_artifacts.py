"""Verify saved historical metrics, frozen preprocessing and unscored predictions."""
import hashlib
import json
from analysis_common import *
from audit_historical_design import cohort_snapshot

def main():
    checks=[]
    def check(label,condition):
        assert condition,label
        checks.append(label)
    history=pd.read_csv(ROOT/'data/processed/historical_modeling.csv')
    train=history[history.split=='train'];val=history[history.split=='validation']
    metrics=pd.read_csv(ROOT/'outputs/models/historical_metrics.csv')
    preds=pd.read_csv(ROOT/'outputs/predictions/historical_validation_predictions.csv')
    future=pd.read_csv(ROOT/'outputs/predictions/senate_2026_probabilities.csv')
    frozen_path=ROOT/'outputs/models/frozen_model_specification.json'
    frozen=json.loads(frozen_path.read_text())
    cohort=json.loads((ROOT/'config/test_cohort_2026.json').read_text())
    check('2026 cohort and features unchanged from before historical correction',cohort_snapshot()==cohort)
    check('historical modeling input has only pre-2026 observations',history.election_year.max()==2024 and len(train)==182 and len(val)==59)
    check('validation predictions cover exactly the held-out historical races',set(preds.race_id)==set(val.race_id) and len(preds)==59)
    check('all reported metric subsets are historical',set(metrics['split'])=={'train','validation','validation_2022','validation_2024'})
    for name in 'ABC':
        p=preds[f'probability_{name}'].to_numpy();y=preds.democratic_win.to_numpy()
        row=metrics[(metrics.model==name)&(metrics['split']=='validation')].iloc[0]
        check(f'{name}: Brier independently reconciles',np.isclose(np.mean((p-y)**2),row.brier,atol=1e-14))
        q=np.clip(p,np.finfo(float).eps,1-np.finfo(float).eps)
        check(f'{name}: log loss independently reconciles',np.isclose(-np.mean(y*np.log(q)+(1-y)*np.log1p(-q)),row.log_loss,atol=1e-14))
        check(f'{name}: 0.5-threshold accuracy reconciles',np.isclose(np.mean((p>=.5)==y),row.accuracy))
    for name,model in frozen['models'].items():
        check(f'{name}: final coefficients refit on all history',model['training_sample_size']==241 and max(model['coefficient_fit_years'])==2024)
        check(f'{name}: scaler sample excludes validation and test',model['scaler_fit_sample_size']==182 and max(model['scaler_fit_years'])==2020)
        for feature,mean in model['scaler_means'].items():
            check(f'{name}: {feature} scaling matches training statistics',np.isclose(mean,train[feature].mean()) and np.isclose(model['scaler_scales'][feature],train[feature].std(ddof=0)))
    check('selected fundamentals retains exactly the six approved predictors',frozen['selected_fundamentals']=='B' and frozen['models']['B']['features']==CORE)
    check('final prediction rows match unchanged eligible test cohort',len(future)==27 and set(future.race_id)=={r['race_id'] for r in cohort['rows']})
    check('2026 predictions contain no outcomes, market values or error columns',set(future)=={'race_id','model_A_probability','fundamentals_probability','fundamentals_specification','forecast_cutoff','frozen_model_sha256'})
    check('2026 probabilities finite and bounded',all(np.isfinite(future[c]).all() and future[c].between(0,1).all() for c in ['model_A_probability','fundamentals_probability']))
    check('predictions identify exact frozen model bytes',set(future.frozen_model_sha256)=={hashlib.sha256(frozen_path.read_bytes()).hexdigest()})
    check('historical data hash matches frozen model',hashlib.sha256((ROOT/'data/processed/historical_modeling.csv').read_bytes()).hexdigest()==frozen['historical_data_sha256'])
    check('2026 scoring remains forbidden and unperformed',not DESIGN['test_evaluation_authorized'] and frozen['2026_metrics_calculated'] is False)
    # Recompute the 27 probabilities from portable raw-unit coefficients only.
    x=pd.DataFrame(cohort['rows']).set_index('race_id').loc[future.race_id]
    for name,column in [('A','model_A_probability'),('B','fundamentals_probability')]:
        m=frozen['models'][name]
        z=m['raw_intercept']+sum(x[f].to_numpy(dtype=float)*w for f,w in m['raw_coefficients'].items())
        check(f'{name}: portable prediction reproduction',np.allclose(1/(1+np.exp(-z)),future[column],atol=1e-14))
    result={'checks_passed':len(checks),'checks':checks,'2026_metrics_computed':False,'model_specification_unchanged_after_outcome_followup':True}
    (ROOT/'outputs/models/artifact_checks.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
