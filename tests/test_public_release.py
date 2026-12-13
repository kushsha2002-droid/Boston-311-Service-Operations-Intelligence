from pathlib import Path
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]/"public_data"
def test_public_release():
    m=pd.read_csv(ROOT/"monthly.csv"); o=pd.read_csv(ROOT/"overview.csv").iloc[0]
    assert len(m)==24 and m.requests.sum()==614547
    for c in o.index: assert m[c].sum()==o[c]
    assert round(100*o.sla_met/o.sla_eligible,2)==73.13
    f=pd.read_csv(ROOT/"forecast_holdout.csv")
    a=(f.actual-f.seasonal_naive).abs().mean(); b=(f.actual-f.training_mean).abs().mean()
    assert round(100*(1-a/b),1)==51.6
    for p in ROOT.glob("*.csv"):
        d=pd.read_csv(p); assert "case_id" not in d
        for c in set(d)&set(o.index): assert not d[c].between(1,9).any()
