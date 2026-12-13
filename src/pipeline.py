"""Boston 311 legacy cohort analysis. Local Boston wall-clock timestamps; no personal fields exported."""
from pathlib import Path
import argparse, hashlib, json, re
import pandas as pd
import numpy as np
START=pd.Timestamp('2023-01-01'); END=pd.Timestamp('2025-01-01')
FIELDS=['case_id','opened','target','closed','department','neighborhood','service_type','status']
ALIASES={'case_id':['case_enquiry_id'],'opened':['open_dt'],'target':['sla_target_dt','target_dt'],'closed':['closed_dt'],'department':['department'],'neighborhood':['neighborhood'],'service_type':['type'],'status':['case_status']}
UNKNOWN='(Unknown)'

def normalize(raw):
    raw=raw.copy(); raw.columns=[str(x).strip().lower().replace('\ufeff','') for x in raw.columns]
    if raw.columns.duplicated().any(): raise ValueError('Duplicate source headers')
    out=pd.DataFrame(index=raw.index)
    for k,options in ALIASES.items():
        cols=[c for c in options if c in raw]
        if not cols: raise ValueError(f'Missing required field {k}: {options}')
        if len(cols)>1: raise ValueError(f'Ambiguous source aliases for {k}: {cols}')
        out[k]=raw[cols[0]].astype('string').str.strip().replace('',pd.NA)
    return out

def parse_dates(s):
    # Legacy source uses local wall-clock time; reject timezone-bearing text rather than silently shift dates.
    if s.dropna().str.contains(r'(?:Z|[+-]\d{2}:?\d{2})$',regex=True).any():
        raise ValueError('Timezone-bearing source timestamps: review timezone convention before running')
    try: return pd.to_datetime(s,format='mixed',errors='coerce') if int(pd.__version__.split('.')[0])>=2 else pd.to_datetime(s,errors='coerce')
    except Exception as e: raise ValueError('Could not parse source timestamps') from e

def clean(raw):
    x=normalize(raw); audit={'raw_rows':len(x)}
    # Deduplication is on the analytical projection, not irrelevant source columns.
    y=x.drop_duplicates().copy(); audit['projected_duplicate_rows']=len(x)-len(y)
    missing=y.case_id.isna(); audit['missing_id_rows']=int(missing.sum()); y=y.loc[~missing].copy()
    conflict=y.case_id.duplicated(keep=False); audit['conflicting_id_rows']=int(conflict.sum()); y=y.loc[~conflict].copy()
    for c in ['opened','target','closed']:
        y[c+'_invalid']=y[c].notna() & parse_dates(y[c]).isna()
        y[c]=parse_dates(y[c]); audit[c+'_parse_errors']=int(y[c+'_invalid'].sum())
    bad=y.opened.isna(); audit['missing_or_invalid_open_rows']=int(bad.sum()); y=y.loc[~bad].copy()
    in_scope=(y.opened>=START)&(y.opened<END); audit['outside_cohort_rows']=int((~in_scope).sum()); y=y.loc[in_scope].copy()
    for c in ['department','neighborhood','service_type']:
        y[c]=y[c].fillna(UNKNOWN)
        audit['unknown_'+c]=int(y[c].eq(UNKNOWN).sum())
    bad_close=y.closed_invalid | (y.closed.notna() & (y.closed<y.opened))
    # A closed source status with no valid date is unclassifiable at the historical cutoff.
    closed_status=y.status.str.lower().eq('closed').fillna(False)
    ambiguous=bad_close | (closed_status & y.closed.isna())
    y['closure_known']=~ambiguous
    y['closed_by_cutoff']=y.closure_known & y.closed.notna() & (y.closed<END)
    y['not_closed_by_cutoff']=y.closure_known & ~y.closed_by_cutoff
    y['closure_unknown']=~y.closure_known
    y['close_hours']=((y.closed-y.opened).dt.total_seconds()/3600).where(y.closed_by_cutoff)
    y['target_valid']=y.target.notna() & ~y.target_invalid & (y.target>=y.opened)
    # Long future targets are retained but monitored; eligibility requires a due date before cutoff.
    y['target_due']=y.target_valid & (y.target<END)
    y['sla_eligible']=y.target_due & y.closure_known
    y['sla_met']=y.sla_eligible & y.closed_by_cutoff & (y.closed<=y.target)
    y['sla_missed']=y.sla_eligible & ~y.sla_met
    y['overdue_backlog']=y.target_due & y.not_closed_by_cutoff
    y['aged_backlog_30d']=y.not_closed_by_cutoff & ((END-y.opened).dt.total_seconds()>=30*86400)
    y['mature_30d']=(y.opened+pd.Timedelta(days=30)<=END)&y.closure_known
    y['closed_30d']=y.mature_30d & y.closed_by_cutoff & (y.close_hours<=720)
    y['month']=y.opened.dt.strftime('%Y-%m')
    audit['clean_rows']=len(y); audit['closure_unknown_rows']=int(y.closure_unknown.sum()); audit['invalid_or_missing_target_rows']=int((~y.target_valid).sum());audit['target_over_365d_rows']=int((y.target_valid & ((y.target-y.opened).dt.days>365)).sum())
    audit['current_open_with_recorded_close_rows']=int((y.status.str.lower().eq('open').fillna(False)&y.closed.notna()).sum())
    audit['checks']={
        'row_reconciliation':len(x)==sum(audit[k] for k in ['projected_duplicate_rows','missing_id_rows','conflicting_id_rows','missing_or_invalid_open_rows','outside_cohort_rows','clean_rows']),
        'unique_ids':y.case_id.is_unique,'cohort_dates':bool(y.opened.between(START,END,inclusive='left').all()),
        'closure_partition':bool((y[['closed_by_cutoff','not_closed_by_cutoff','closure_unknown']].sum(axis=1)==1).all()),
        'nonnegative_duration':bool(y.close_hours.dropna().ge(0).all()),'sla_partition':bool((y.sla_met.astype(int)+y.sla_missed.astype(int)==y.sla_eligible.astype(int)).all()),
        'overdue_subset':bool((~y.overdue_backlog|y.not_closed_by_cutoff).all()),'maturity_subset':bool((~y.closed_30d|y.mature_30d).all())}
    if not all(audit['checks'].values()): raise AssertionError(audit)
    return y,audit

COUNT_COLS=['closed_by_cutoff','not_closed_by_cutoff','closure_unknown','sla_eligible','sla_met','sla_missed','overdue_backlog','aged_backlog_30d','mature_30d','closed_30d']
def aggregate(x,keys):
    z=x.copy(); z['requests']=1
    cols=['requests']+COUNT_COLS
    if keys: a=z.groupby(keys,dropna=False,observed=True)[cols].sum().reset_index()
    else: a=pd.DataFrame([z[cols].sum()])
    for name,num,den in [('sla_rate','sla_met','sla_eligible'),('closure_30d_rate','closed_30d','mature_30d')]:
        a[name]=a[num].div(a[den].replace(0,np.nan))
    return a

def forecast(x):
    # Retrospective 2024 holdout: compare 2023 same-month baseline with 2023 mean. No 2025 claims.
    m=x.groupby('month').size().reindex(pd.period_range('2023-01','2024-12',freq='M').astype(str))
    if m.isna().any(): return None,{'status':'skipped: incomplete monthly coverage'}
    train=m.iloc[:12]; test=m.iloc[12:]; a=pd.DataFrame({'month':test.index,'actual':test.values,'seasonal_naive':train.values,'training_mean':train.mean()})
    scores={k:float((a.actual-a[k]).abs().mean()) for k in ['seasonal_naive','training_mean']}
    return a,{'status':'2024 holdout only','MAE':scores}

def run(paths,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    files=[]; frames=[]
    for p in map(Path,paths):
        files.append({'file':p.name,'sha256':hashlib.file_digest(p.open('rb'),'sha256').hexdigest() if hasattr(hashlib,'file_digest') else hashlib.sha256(p.read_bytes()).hexdigest()})
        # Read only necessary columns; never load or publish addresses or comments.
        allowed={c for opts in ALIASES.values() for c in opts}
        raw=pd.read_csv(p,dtype='string',usecols=lambda c:c.strip().lower().lstrip('\ufeff') in allowed,keep_default_na=True)
        frames.append(normalize(raw).rename(columns={k:ALIASES[k][0] for k in FIELDS}))
    x,audit=clean(pd.concat(frames,ignore_index=True)); audit['sources']=files; audit['cohort']='2023-01-01 to 2024-12-31';audit['cutoff_exclusive']=str(END)
    if x.empty: raise ValueError('No records in scope')
    # Only separate, preaggregated public marts; avoid case-level data and tiny cross-filter cells.
    marts={'overview':[], 'monthly':['month'],'department':['department'],'neighborhood':['neighborhood'],'service_type':['service_type'],'department_month':['department','month'],'department_service':['department','service_type']}
    for name,keys in marts.items():
        a=aggregate(x,keys); assert int(a.requests.sum())==len(x),name
        a.to_csv(out/(name+'.csv'),index=False)
    stats=x.groupby('department').close_hours.agg(['count','median',lambda v:v.quantile(.9)]).reset_index().rename(columns={'count':'closed_duration_n','median':'median_close_hours','<lambda_0>':'p90_close_hours'})
    stats.to_csv(out/'closure_duration.csv',index=False)
    f,score=forecast(x);audit['forecast']=score
    if f is not None:f.to_csv(out/'forecast_holdout.csv',index=False)
    elif (out/'forecast_holdout.csv').exists():(out/'forecast_holdout.csv').unlink()
    (out/'validation.json').write_text(json.dumps(audit,indent=2,default=str))
    # Private, case-level analytical projection for warehouse import. No address, comments, photos, or coordinates.
    private=out/'private';private.mkdir(exist_ok=True)
    x[['case_id','opened','target','closed','department','neighborhood','service_type','month','close_hours']+COUNT_COLS].to_csv(private/'fact_requests.csv',index=False)
    summary=aggregate(x,[]).iloc[0]; dept=aggregate(x,['department']); eligible=dept[dept.sla_eligible>=100].sort_values(['sla_missed','sla_eligible'],ascending=False)
    report=['# Boston 311 — executive decision brief','',f'**Scope:** {len(x):,} eligible unique requests opened in 2023–2024; reconstructed using recorded closure dates before January 1, 2025. Not a current citywide backlog.', '',f'- {int(summary.closed_by_cutoff):,} recorded closed by cutoff; {int(summary.not_closed_by_cutoff):,} not recorded closed; {int(summary.closure_unknown):,} unclassifiable.',f'- {int(summary.overdue_backlog):,} not recorded closed with a valid target already due.']
    if pd.notna(summary.sla_rate):report.append(f'- {summary.sla_rate:.1%} of {int(summary.sla_eligible):,} evaluable due-date cases met target (includes unresolved overdue cases as misses).')
    if len(eligible):
        top=eligible.iloc[0];report += ['', '## Proposed operational action',f'Prioritize a case-review pilot in **{top.department}**, the department with the most missed due-date cases among departments with at least 100 eligible cases ({int(top.sla_missed):,} missed of {int(top.sla_eligible):,}). Break down by service type and age before reallocating resources.']
    report+=['','## Measurement and limits','Track weekly overdue count, eligible target-attainment rate, 30-day closure rate, and median/P90 closure hours within comparable service types. Compare with a documented baseline; do not infer causal effects from this observational data. Recorded closure is not proof of completed service. Historical cohort omits requests opened before 2023 and later requests. Reporting propensity, case mix, revisions and unknown dates limit comparisons. Demand forecast is a historical holdout benchmark, not a current forecast.','', 'Source: City of Boston, Analyze Boston, 311 Service Requests (legacy 2023 and 2024).']
    (out/'executive_brief.md').write_text('\n'.join(report)+'\n');return audit

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('csv',nargs='+');p.add_argument('--out',default='outputs');args=p.parse_args();print(json.dumps(run(args.csv,args.out),indent=2))
