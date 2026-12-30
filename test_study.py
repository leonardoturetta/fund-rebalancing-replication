import numpy as np
import pandas as pd

import study


def flat(days=60, stock=0.0, bond=0.0):
    index = pd.bdate_range("2020-01-01", periods=days)
    return pd.Series(stock, index), pd.Series(bond, index)


def test_no_moves_means_no_signal():
    threshold, calendar = study.signals(*flat())
    assert threshold.abs().max() < 1e-9 and calendar.abs().max() < 1e-9


def test_one_day_drift_by_hand():
    # 60 grows 10% to 66, bonds stay at 40: 66 / 106 = 62.264%
    assert abs(study.drift(0.60, 0.10, 0.0) - 66 / 106) < 1e-12


def test_stock_rally_makes_funds_overweight():
    threshold, calendar = study.signals(*flat(stock=0.002))
    assert (threshold > 0).all() and (calendar > 0).all()


def test_calendar_resets_each_month():
    _, calendar = study.signals(*flat(stock=0.002))
    first_of_feb = calendar[calendar.index.month == 2].iloc[0]
    assert abs(first_of_feb - calendar.iloc[0]) < 1e-9 < calendar[calendar.index.month == 1].iloc[-1] - first_of_feb


def test_signal_cannot_see_the_future():
    rng = np.random.default_rng(1)
    index = pd.bdate_range("2020-01-01", periods=300)
    s, b = pd.Series(rng.normal(0, 0.01, 300), index), pd.Series(rng.normal(0, 0.004, 300), index)
    before = study.signals(s, b)
    s2 = s.copy()
    s2.iloc[200:] = 0.05
    after = study.signals(s2, b)
    for x, y in zip(before, after):
        assert np.allclose(x.iloc[:200], y.iloc[:200])


def test_random_prices_give_no_effect():
    rng = np.random.default_rng(7)
    index = pd.bdate_range("2000-01-01", periods=5000)
    s, b = pd.Series(rng.normal(0, 0.01, 5000), index), pd.Series(rng.normal(0, 0.004, 5000), index)
    threshold, _ = study.signals(s, b)
    d = pd.DataFrame({"threshold": threshold, "next_day": (s - b).shift(-1) * 1e4})
    assert abs(study.regress(d, columns=("threshold",))["threshold"]["t"]) < 3
