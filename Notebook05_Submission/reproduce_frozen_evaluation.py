# Reproduce the already-completed evaluation with unchanged settings.
# This is not a new independent test. Run from the package root.
from pathlib import Path
import hashlib
import json
import platform
import warnings

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import sklearn
from IPython.display import display, Markdown
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.exceptions import ConvergenceWarning
from sklearn.metrics import (average_precision_score, roc_auc_score, precision_score,
                            recall_score, f1_score, brier_score_loss, precision_recall_curve,
                            confusion_matrix, ConfusionMatrixDisplay)
from sklearn.calibration import calibration_curve

SEED = 538
USE_NOTEBOOK04_CONTEXT = False
RUN_FINAL_TEST = False  # Change only after the team freezes features/models/threshold rules.
TRAIN_END, VALID_END, LAST_YEAR = 2017, 2021, 2025

ROOT = next((p for p in [Path.cwd(), *Path.cwd().parents]
             if (p / 'data/processed/injuries_clean.csv.gz').is_file()), None)
if ROOT is None:
    raise FileNotFoundError('Open the extracted MineBig project folder, then run this notebook.')
DATA = ROOT / 'data/processed'
OUT = ROOT / 'reports/notebook05' / ('with_context' if USE_NOTEBOOK04_CONTEXT else 'core')
OUT.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({'figure.dpi': 110, 'axes.spines.top': False, 'axes.spines.right': False})
pd.set_option('display.max_columns', 30)
print('Project folder:', ROOT)
print('scikit-learn:', sklearn.__version__)


input_path = DATA / ('injuries_model.csv.gz' if USE_NOTEBOOK04_CONTEXT else 'injuries_clean.csv.gz')
if not input_path.exists():
    raise FileNotFoundError(f'{input_path.name} is missing. Run notebook 04 first or set USE_NOTEBOOK04_CONTEXT=False.')
inj = pd.read_csv(input_path, dtype={'MINE_ID': str, 'DOCUMENT_NO': str,
                                    'SUBUNIT_CD': str, 'DEGREE_INJURY_CD': str})
assert inj['DOCUMENT_NO'].notna().all() and inj['DOCUMENT_NO'].is_unique
assert inj['MINE_ID'].str.fullmatch(r'\d{7}').all()
assert inj['DEGREE_INJURY_CD'].isin(['01','02','03','04','05','06']).all()
for target, codes in {'serious': ['01','02'], 'lost_time': ['01','02','03','04']}.items():
    assert inj[target].isin([0, 1]).all()
    assert inj[target].eq(inj['DEGREE_INJURY_CD'].isin(codes).astype(int)).all()
dates = pd.to_datetime(inj['ACCIDENT_DT'], errors='raise')
assert dates.dt.year.eq(inj['CAL_YR']).all()
n_original = len(inj)
inj = inj.loc[inj['CAL_YR'].between(2000, LAST_YEAR)].copy()
print(f'Loaded {n_original:,} records; kept {len(inj):,}; excluded {n_original-len(inj):,} outside 2000–2025.')
inj['split'] = np.select([inj['CAL_YR'] <= TRAIN_END, inj['CAL_YR'] <= VALID_END],
                         ['train', 'validation'], default='test')
train = inj.loc[inj['split'].eq('train')].copy()
valid = inj.loc[inj['split'].eq('validation')].copy()
test = inj.loc[inj['split'].eq('test')].copy()
assert train['CAL_YR'].max() < valid['CAL_YR'].min() <= valid['CAL_YR'].max() < test['CAL_YR'].min()
for frame in [train, valid]:
    for target in ['serious', 'lost_time']:
        assert frame[target].nunique() == 2
split_table = inj.groupby('split').agg(first_year=('CAL_YR','min'), last_year=('CAL_YR','max'),
                                     records=('DOCUMENT_NO','size'), mines=('MINE_ID','nunique'))
display(split_table.loc[['train','validation','test']])
display(train[['serious','lost_time']].agg(['sum','mean']).rename(index={'sum':'positive records','mean':'positive fraction'}))
split_table.to_csv(OUT / 'split_counts.csv')


NUMERIC = ['CAL_YR', 'TOT_EXPER', 'MINE_EXPER', 'JOB_EXPER', 'is_contractor']
CATEGORICAL = ['COAL_METAL_IND', 'SUBUNIT', 'OCCUPATION']
CONTEXT = ['mine_hours_prev', 'mine_rate_prev', 'mine_n_insp_prev',
           'mine_insp_hours_prev', 'mine_n_viol_prev', 'mine_n_ss_prev', 'mine_ss_per_200k_prev']
if USE_NOTEBOOK04_CONTEXT:
    missing = set(CONTEXT) - set(inj.columns)
    assert not missing, f'Missing notebook 04 fields: {missing}'
    NUMERIC += CONTEXT
FEATURES = NUMERIC + CATEGORICAL
assert not set(FEATURES) & {'serious','lost_time','DEGREE_INJURY_CD','DOCUMENT_NO','MINE_ID'}

def prepare_features(frame):
    X = frame[FEATURES].copy()
    for col in NUMERIC:
        X[col] = pd.to_numeric(X[col], errors='coerce').replace([np.inf, -np.inf], np.nan)
    experience = ['TOT_EXPER','MINE_EXPER','JOB_EXPER']
    for col in experience:
        X.loc[~X[col].between(0, 60), col] = np.nan
    inconsistent = (X['JOB_EXPER'] > X['TOT_EXPER']) | (X['MINE_EXPER'] > X['TOT_EXPER'])
    X.loc[inconsistent, experience] = np.nan
    for col in CATEGORICAL:
        X[col] = X[col].astype(object)
        X[col] = X[col].replace({'Unknown': np.nan, 'NOT MARKED': np.nan, '': np.nan})
    # Deterministic transformation; no information is learned from validation/test.
    if USE_NOTEBOOK04_CONTEXT:
        for col in CONTEXT:
            X.loc[X[col] < 0, col] = np.nan
            X[col] = np.log1p(X[col])
    return X

X_train, X_valid = prepare_features(train), prepare_features(valid)
missing_table = pd.DataFrame({'training_missing_pct': X_train.isna().mean()*100,
                              'validation_missing_pct': X_valid.isna().mean()*100})
display(missing_table.round(2))
missing_table.to_csv(OUT / 'feature_missingness.csv')
assert not X_train[NUMERIC].isna().all().any(), 'A numeric input is entirely missing in training.'



# Frozen before inspecting final-test model scores.
FINAL_LAST_YEAR=2025
FINAL_OUT=OUT/'reproduced_final_test'
FINAL_OUT.mkdir(parents=True,exist_ok=True)
FROZEN_MODELS={
    'serious': {'kind':'logistic','C':1.0},
    'lost_time': {'kind':'forest','n_estimators':150,'max_depth':12,
                  'min_samples_leaf':30,'max_features':0.5}
}
FROZEN_FRACTIONS={'serious':387/21139,'lost_time':0.10}
frozen_design={'training_years':[2000,2021],'test_years':[2022,2025],
    'models':FROZEN_MODELS,'review_fractions':FROZEN_FRACTIONS,
    'selection_basis':'Section 10 mean AP over two earlier validation periods',
    'seed':SEED,'sklearn':sklearn.__version__,
    'injury_sha256':hashlib.sha256(input_path.read_bytes()).hexdigest(),
    'prediction_setting':'Reported-injury severity; prior-year inputs updated annually, fitted models fixed.'}
design_path=FINAL_OUT/'frozen_design.json'
if design_path.exists():
    assert json.loads(design_path.read_text())==frozen_design, 'Existing final design differs: do not retune after testing.'
else:
    design_path.write_text(json.dumps(frozen_design,indent=2))
train=inj.loc[inj.CAL_YR.between(2000,2021)].copy()
valid=inj.loc[inj.CAL_YR.between(2022,2025)].copy()
assert train.CAL_YR.max()<valid.CAL_YR.min()
assert len(train)==205000 and len(valid)==20278
print('FINAL FIT: 2000–2021:',len(train),'reports; FINAL TEST: 2022–2025:',len(valid),'reports')
# Section 6C: extended-input ablation. This experiment does not change Section 5 or 7.
import zipfile

EXT_OUT = FINAL_OUT / 'features'
EXT_OUT.mkdir(parents=True, exist_ok=True)
# Raw enforcement is reduced to immutable identifiers and event dates only.
# Do not use later penalties, later vacate decisions, or injury outcomes from citations.
def build_prior_enforcement():
    cache = DATA / 'severity05_final_enforcement_through2024.csv.gz'
    audit_path = DATA / 'severity05_final_enforcement_through2024_audit.json'
    if cache.exists() and audit_path.exists():
        audit = json.loads(audit_path.read_text())
        assert hashlib.sha256(cache.read_bytes()).hexdigest() == audit['cache_sha256']
        return pd.read_csv(cache, dtype={'MINE_ID':str}), audit
    tables, audit = [], {}
    specs = [('Inspections', 'EVENT_NO', 'INSPECTION_END_DT', 'prior_inspections'),
             ('Violations', 'VIOLATION_NO', 'VIOLATION_ISSUE_DT', 'prior_violations')]
    for name, identifier, date_col, feature in specs:
        candidates = [ROOT/'data/raw'/f'{name}.zip', ROOT/'data'/f'{name}.zip', ROOT/f'{name}.zip']
        path = next((p for p in candidates if p.exists()), None)
        if path is None:
            raise FileNotFoundError(f'Place {name}.zip in {ROOT / "data/raw"}. '
                                    'These are the original MSHA files used by notebook 03.')
        pieces = []
        with zipfile.ZipFile(path) as z:
            member = next(n for n in z.namelist() if n.lower().endswith('.txt'))
            with z.open(member) as stream:
                for chunk in pd.read_csv(stream, sep='|', encoding='latin1', dtype=str,
                        usecols=[identifier,'MINE_ID',date_col], chunksize=200000):
                    pieces.append(chunk)
        raw = pd.concat(pieces, ignore_index=True)
        n_raw = len(raw)
        for col in raw:
            raw[col] = raw[col].str.strip()
        raw['MINE_ID'] = raw['MINE_ID'].str.zfill(7)
        raw = raw.drop_duplicates()
        # If one report ID points to conflicting dates/mines, exclude it rather than guess.
        conflicts = raw.loc[raw[identifier].duplicated(keep=False), identifier].dropna().unique()
        raw = raw.loc[raw[identifier].notna() & ~raw[identifier].isin(conflicts)].copy()
        dt = pd.to_datetime(raw[date_col], format='%m/%d/%Y', errors='coerce')
        usable = dt.notna() & raw['MINE_ID'].str.fullmatch(r'\d{7}',na=False)
        raw = raw.loc[usable].copy()
        raw['source_year'] = dt.loc[usable].dt.year.astype(int)
        counts = raw.groupby(['MINE_ID','source_year']).size().rename(feature).reset_index()
        # Retain source records only through 2024; each input joins to the preceding year.
        years = sorted(counts['source_year'].unique().tolist())
        counts = counts.loc[counts['source_year'].between(1999, FINAL_LAST_YEAR-1)].copy()
        tables.append(counts)
        audit[name] = {'raw_rows':n_raw, 'conflicting_ids_excluded':len(conflicts),
                       'unique_usable_events':len(raw), 'years_present':years,
                       'source_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
                       'date_definition':date_col}
    result = tables[0].merge(tables[1], on=['MINE_ID','source_year'], how='outer',validate='one_to_one')
    for name, _, _, feature in specs:
        covered = result['source_year'].isin(audit[name]['years_present'])
        result.loc[covered,feature] = result.loc[covered,feature].fillna(0)
    result.to_csv(cache,index=False,compression='gzip')
    audit['cache_sha256'] = hashlib.sha256(cache.read_bytes()).hexdigest()
    audit_path.write_text(json.dumps(audit,indent=2))
    return result, audit

enforcement, enforcement_audit = build_prior_enforcement()
# A few pre-2000 violations do not establish complete annual coverage.
enforcement = enforcement.loc[enforcement['source_year'].between(2000,FINAL_LAST_YEAR-1)].copy()
exposure_path = DATA / 'mine_year_exposure.csv.gz'
exposure = pd.read_csv(exposure_path, dtype={'MINE_ID':str})
assert not exposure.duplicated(['MINE_ID','CAL_YR']).any()
exposure = exposure.loc[exposure['CAL_YR'].between(2000,FINAL_LAST_YEAR-1),
                        ['MINE_ID','CAL_YR','hours','avg_employees']].copy()
exposure = exposure.rename(columns={'CAL_YR':'source_year','hours':'prior_operator_hours',
                                    'avg_employees':'prior_operator_employees'})
past = inj.loc[inj['CAL_YR'].between(2000,FINAL_LAST_YEAR-1)].groupby(['MINE_ID','CAL_YR']).agg(
    prior_injuries=('DOCUMENT_NO','size'), prior_serious=('serious','sum'),
    prior_lost_time=('lost_time','sum')).reset_index().rename(columns={'CAL_YR':'source_year'})
history = exposure.merge(past,on=['MINE_ID','source_year'],how='outer',validate='one_to_one',indicator=True)
for c in ['prior_injuries','prior_serious','prior_lost_time']:
    history.loc[history['_merge'].eq('left_only'),c] = 0
history = history.drop(columns='_merge')
# Counts include all selected injuries (including contractors); operator hours are a size
# covariate, not a denominator for a mismatched injury rate.
history['prior_serious_share'] = history['prior_serious'] / history['prior_injuries'].replace(0,np.nan)
history['prior_lost_time_share'] = history['prior_lost_time'] / history['prior_injuries'].replace(0,np.nan)
history = history.merge(enforcement,on=['MINE_ID','source_year'],how='outer',validate='one_to_one')
history['CAL_YR'] = history['source_year'] + 1

EXTRA_GROUPS = {
    'Activity': ([], ['ACTIVITY']),
    'Equipment': ([], ['MINING_EQUIP']),
    'Underground details': ([], ['UG_LOCATION','UG_MINING_METHOD']),
    'Shift timing': (['hours_into_shift'], ['shift_start_band']),
    'Mine history': (['prior_operator_hours','prior_operator_employees','prior_injuries',
                     'prior_serious_share','prior_lost_time_share'], []),
    'Enforcement history': (['prior_inspections','prior_violations'], []),
}
def clock_minutes(series):
    x = pd.to_numeric(series,errors='coerce')
    x = x.mask(x.eq(2400),0)
    valid_clock = x.eq(x.round()) & (x//100).between(0,23) & (x%100).between(0,59)
    return ((x//100)*60 + x%100).where(valid_clock)

def prepare_extended(frame):
    result = prepare_features(frame).copy()
    for c in ['ACTIVITY','MINING_EQUIP','UG_LOCATION','UG_MINING_METHOD']:
        result[c] = frame[c].astype(object).replace({'Unknown':np.nan,'NOT MARKED':np.nan,'':np.nan})
    is_ug = frame['SUBUNIT'].eq('UNDERGROUND')
    for c in ['UG_LOCATION','UG_MINING_METHOD']:
        result.loc[~is_ug,c] = 'Not underground'
    start, accident = clock_minutes(frame['SHIFT_BEGIN_TIME']), clock_minutes(frame['ACCIDENT_TIME'])
    hours = ((accident-start)%1440)/60
    # Overnight shifts are allowed; durations >16h are ambiguous and set missing.
    result['hours_into_shift'] = hours.where(hours.le(16))
    result['shift_start_band'] = pd.cut(start,[-1,359,719,1079,1439],
                      labels=['00–05','06–11','12–17','18–23']).astype(object)
    keys = frame[['DOCUMENT_NO','MINE_ID','CAL_YR']].copy()
    joined = keys.merge(history,on=['MINE_ID','CAL_YR'],how='left',sort=False,validate='many_to_one')
    assert joined['DOCUMENT_NO'].tolist() == keys['DOCUMENT_NO'].tolist()
    available = joined['source_year'].notna()
    assert (joined.loc[available,'source_year'] < joined.loc[available,'CAL_YR']).all()
    for name,feature in [('Inspections','prior_inspections'),('Violations','prior_violations')]:
        # No matched events is zero only for observed mine-years in covered source years.
        covered = (joined['CAL_YR']-1).isin(enforcement_audit[name]['years_present']) & joined['CAL_YR'].gt(2000)
        observed = joined['prior_operator_hours'].notna() | joined['prior_injuries'].notna()
        joined.loc[covered & observed,feature] = joined.loc[covered & observed,feature].fillna(0)
    for c in EXTRA_GROUPS['Mine history'][0] + EXTRA_GROUPS['Enforcement history'][0]:
        values = pd.to_numeric(joined[c],errors='coerce').to_numpy()
        values = np.where(values>=0,values,np.nan)
        result[c] = values if c.endswith('_share') else np.log1p(values)
    return result

EXT_TRAIN, EXT_VALID = prepare_extended(train), prepare_extended(valid)
assert len(EXT_TRAIN)==len(train) and len(EXT_VALID)==len(valid)
extended_missing = pd.DataFrame({'training_missing_pct':EXT_TRAIN.isna().mean()*100,
                                 'validation_missing_pct':EXT_VALID.isna().mean()*100})
display(extended_missing.round(2))
extended_missing.to_csv(EXT_OUT/'missingness.csv')
print('Final fitting and test records retained:',len(train),len(valid))
print('Final features prepared; no models have been scored yet.')



# Fixed ordinary logistic regression: comparisons isolate feature changes.
# AP is threshold-independent; do not compare accuracy on these imbalanced targets.
def extended_pipeline(nums, cats):
    blocked = {'serious','lost_time','DEGREE_INJURY','DEGREE_INJURY_CD',
               'severity_group','DAYS_LOST','DAYS_RESTRICT','DOCUMENT_NO','MINE_ID',
               'actual','target','score','flagged'}
    assert not blocked.intersection(nums + cats), 'Outcome/identifier leakage: remove blocked predictors.'
    assert len(nums + cats) == len(set(nums + cats)), 'Duplicate predictor columns.'
    prep = ColumnTransformer([
        ('numeric', Pipeline([('impute',SimpleImputer(strategy='median',add_indicator=True)),
                              ('scale',StandardScaler())]),nums),
        ('category', Pipeline([('impute',SimpleImputer(strategy='constant',fill_value='Missing')),
             ('encode',OneHotEncoder(handle_unknown='infrequent_if_exist',min_frequency=50))]),cats)])
    return Pipeline([('prepare',prep),('model',LogisticRegression(C=1,solver='liblinear',
                             max_iter=2000,random_state=SEED))])

GROUPS = {
    'Year':(['CAL_YR'],[]),
    'Experience':(['TOT_EXPER','MINE_EXPER','JOB_EXPER'],[]),
    'Contractor':(['is_contractor'],[]),
    'Sector':([],['COAL_METAL_IND']),
    'Work area':([],['SUBUNIT']),
    'Occupation':([],['OCCUPATION']),
    **EXTRA_GROUPS,
}
# Optional notebook04 context remains a fixed control if explicitly enabled.
fixed_nums = [c for c in NUMERIC if c not in sum([v[0] for v in GROUPS.values()],[])]
all_num = fixed_nums + sum([v[0] for v in GROUPS.values()],[])
all_cat = sum([v[1] for v in GROUPS.values()],[])
extended_experiments = {'Core baseline':(list(NUMERIC),list(CATEGORICAL)),
                        'All additional inputs':(all_num,all_cat)}
for group,(nums,cats) in EXTRA_GROUPS.items():
    extended_experiments['Core + '+group] = (list(NUMERIC)+nums,list(CATEGORICAL)+cats)
for group,(nums,cats) in GROUPS.items():
    extended_experiments['Remove '+group] = ([c for c in all_num if c not in nums],
                                           [c for c in all_cat if c not in cats])

from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import average_precision_score,roc_auc_score,brier_score_loss
from concurrent.futures import ThreadPoolExecutor,as_completed
import joblib

def final_fit(target):
    # Same expanded features and preprocessing as the selected Section 10 candidates.
    model=extended_pipeline(all_num,all_cat)
    settings=FROZEN_MODELS[target].copy()
    kind=settings.pop('kind')
    if kind=='forest':
        model.set_params(model=RandomForestClassifier(**settings,random_state=SEED,n_jobs=2))
    else:
        model.set_params(model__C=settings['C'])
    with warnings.catch_warnings():
        warnings.simplefilter('error',ConvergenceWarning)
        model.fit(EXT_TRAIN,train[target])
    p=model.predict_proba(EXT_VALID)[:,1]
    assert np.isfinite(p).all()
    joblib.dump(model,FINAL_OUT/(target+'_model.joblib'))
    print('Finished frozen model:',target,flush=True)
    return target,p

final_predictions={}
with ThreadPoolExecutor(max_workers=2) as pool:
    for future in as_completed([pool.submit(final_fit,t) for t in FROZEN_MODELS]):
        target,p=future.result()
        final_predictions[target]=p
        # Save predictions immediately; no refitting based on their performance.
        pd.DataFrame({'DOCUMENT_NO':valid.DOCUMENT_NO,'score':p}).to_csv(
            FINAL_OUT/(target+'_scores.csv.gz'),index=False,compression='gzip')

final_rows=[]
prediction_table=valid[['DOCUMENT_NO','MINE_ID','CAL_YR','serious','lost_time']].reset_index(drop=True).copy()
for target in FROZEN_MODELS:
    y=valid[target].to_numpy(dtype=int)
    p=final_predictions[target]
    k=int(np.ceil(len(y)*FROZEN_FRACTIONS[target]))
    chosen=np.argsort(-p,kind='stable')[:k]
    flag=np.zeros(len(y),dtype=bool)
    flag[chosen]=True
    tp=int((y*flag).sum()); fp=k-tp; fn=int(y.sum())-tp; tn=len(y)-tp-fp-fn
    reference=np.full(len(y),train[target].mean())
    final_rows.append({'target':target,'model':FROZEN_MODELS[target]['kind'],
       'test_records':len(y),'positive_cases':int(y.sum()),'prevalence':y.mean(),
       'AP':average_precision_score(y,p),'ROC_AUC':roc_auc_score(y,p),
       'Brier':brier_score_loss(y,p),'constant_train_probability_Brier':brier_score_loss(y,reference),
       'flagged':k,'caught':tp,'false_alarms':fp,'missed':fn,'true_negatives':tn,
       'precision':tp/k,'recall':tp/y.sum(),'random_expected_caught':k*y.mean(),
       'lowest_flagged_score':float(p[chosen[-1]])})
    prediction_table[target+'_score']=p
    prediction_table[target+'_flagged']=flag
final_results=pd.DataFrame(final_rows)
final_results.to_csv(FINAL_OUT/'final_metrics.csv',index=False)
prediction_table.to_csv(FINAL_OUT/'final_predictions.csv.gz',index=False,compression='gzip')
display(final_results.round(4))

# Fixed models, no new tuning. Year-by-year AP is descriptive.
annual=[]
for target in FROZEN_MODELS:
    for year in sorted(valid.CAL_YR.unique()):
        mask=valid.CAL_YR.eq(year).to_numpy()
        y=valid.loc[mask,target].to_numpy(dtype=int)
        p=final_predictions[target][mask]
        annual.append({'target':target,'year':int(year),'records':len(y),
           'positive_cases':int(y.sum()),'prevalence':y.mean(),
           'AP':average_precision_score(y,p)})
display(pd.DataFrame(annual).round(4))
pd.DataFrame(annual).to_csv(FINAL_OUT/'year_metrics.csv',index=False)
# Save provenance of expanded history and selected features.
(FINAL_OUT/'feature_provenance.json').write_text(json.dumps({
    'numerical':all_num,'categorical':all_cat,'enforcement':enforcement_audit,
    'exposure_sha256':hashlib.sha256(exposure_path.read_bytes()).hexdigest(),
    'history_source_year_max':int(history.source_year.max()),
    'evaluation_note':'Pooled retrospective top-fraction review of held-out reports, not an online fixed probability threshold.'},indent=2))

# Keep original result snapshots unchanged; check numeric reproducibility separately.
original = pd.read_csv(OUT/'final_test/final_predictions.csv.gz', dtype={'DOCUMENT_NO':str}).set_index('DOCUMENT_NO')
for target, scores in final_predictions.items():
    reference = original.loc[valid.DOCUMENT_NO, target+'_score'].to_numpy()
    # Exact match needs the pinned versions in requirements-reproducible.txt. Other numpy/scikit-learn versions round
    # differently (scores differ by about 1e-4 at most), so the check allows that and reports the largest difference.
    print(f'{target}: largest absolute difference from the original scores {np.max(np.abs(scores - reference)):.1e}')
    np.testing.assert_allclose(scores, reference, rtol=1e-2, atol=1e-3)
print('Reproduced scores match original predictions within tolerance. Original snapshots retained.')
