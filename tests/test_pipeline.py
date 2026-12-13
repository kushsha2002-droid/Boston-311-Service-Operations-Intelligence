import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.pipeline import clean, aggregate, forecast, run
import pandas as pd

def row(i,open='2024-01-01',target='2024-01-03',closed='2024-01-02',status='Closed',department='PWD'):
    return dict(case_enquiry_id=str(i),open_dt=open,sla_target_dt=target,closed_dt=closed,case_status=status,department=department,neighborhood='Roxbury',type='Pothole')
def fixture():
    return pd.DataFrame([row(1),row(1),row(2,closed=None,status='Open'),row(3,closed='2025-01-02'),row(4,closed='2023-12-31'),row(5,closed=None),row(6,target=None),row(7,open='2022-01-01'),row(8),row(8,department='BTD'),row(9,open='bad'),row(None)])
def test_reconciliation_and_cutoff():
    x,a=clean(fixture().assign(case_enquiry_id=lambda d:d.case_enquiry_id.replace('None',None)))
    assert len(x)==6 and all(a['checks'].values());assert a['projected_duplicate_rows']==1;assert a['conflicting_id_rows']==2
    a=aggregate(x,[]).iloc[0];assert a.requests==6 and a.closed_by_cutoff==2 and a.not_closed_by_cutoff==2 and a.closure_unknown==2
    assert a.sla_eligible==3 and a.sla_met==1 and a.sla_missed==2 and a.overdue_backlog==2
    assert a.mature_30d==4 and a.closed_30d==2

def test_boundary_and_missing_target():
    x,_=clean(pd.DataFrame([row(1,open='2024-12-01',target='2025-01-01',closed='2025-01-01'),row(2,open='2024-12-20',closed='2024-12-21',target=None)]))
    assert not x.sla_eligible.any();assert x.not_closed_by_cutoff.sum()==1;assert x.mature_30d.sum()==1

def test_forecast_holdout():
    dates=pd.date_range('2023-01-01','2024-12-01',freq='MS');x=pd.DataFrame({'month':dates.strftime('%Y-%m')});f,s=forecast(x);assert len(f)==12 and s['MAE']['seasonal_naive']==0
    assert forecast(x.iloc[:-1])[0] is None

def test_exports(tmp_path):
    p=tmp_path/'source.csv';fixture().to_csv(p,index=False);out=tmp_path/'outputs';audit=run([p],out);assert all(audit['checks'].values());assert (out/'executive_brief.md').exists();assert 'case_id' not in pd.read_csv(out/'department.csv');assert 'case_id' in pd.read_csv(out/'private/fact_requests.csv')
