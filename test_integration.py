"""Reviewer fixtures that span module boundaries."""
import numpy as np
import pandas as pd
import pytest
import data
import study
from archive import WALL, check_times
from test_core import mk


def test_lifetime_mask_and_exact_vs_alias(monkeypatch):
    when = int(pd.Timestamp("2022-03-01T00:00Z").timestamp()*1000)
    pairs = pd.DataFrame([
        (swap,spot,when+l*60000,when+r*60000)
        for swap,spot in [("A","AA"), ("B#OLD#1","BB")]
        for l,r in [(0,3),(5,8)]
    ],columns=["swap_id","spot_id","start","end"])
    events = {"A":(np.array([1]),np.array([0.])), "B":(np.array([2]),np.array([0.]))}
    monkeypatch.setattr(data,"_read",lambda kind,ids,month,lo,n:
                        {name:np.ones((n,4)) for name in ids})
    out = list(data.panels("2022-03",pairs,{"A":"A","B#OLD#1":"B"},events))
    assert len(out) == 2 and out[1][4][0] == 2
    for _,_,t,a,_,_ in out:
        assert t == when//60000 and a.shape == (31*1440,9)
        assert np.flatnonzero(a[:,8]).tolist() == [0,1,2,5,6,7]


def test_wall():
    with pytest.raises(ValueError):
        check_times([WALL])
    with pytest.raises(ValueError):
        list(data.panels("2023-06",None,None,None))


def test_matched_clock_hour_on_other_days():
    a = mk(1440*4,s=100,p=100)
    a[1500:1503,4:7]=102.
    empty = np.array([])
    result = list(study.scan(a,0,"A","AA",empty,empty,np.random.default_rng(42)))
    assert len(result)==1
    row, control = result[0]
    assert row["t"] == 1502 and row["controls"] == 120
    assert row["net"] > 0
    np.testing.assert_allclose(control, -0.0035)
    # The same trigger with no future dates remains an attempt, unmatched.
    [(row,draw)] = list(study.scan(a[:2000],0,"A","AA",empty,empty,np.random.default_rng(42)))
    assert row["t"] == 1502 and row["controls"] == 0 and draw is None
