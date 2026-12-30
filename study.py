"""Do stocks dip the day after big stock-and-bond funds have to sell them?

Rebuilds the two signals in Harvey, Mazzoleni and Melone, "The Unintended
Consequences of Rebalancing" (NBER working paper 33554), checks them on the
paper's own years, then on the days after the paper's sample ends.
"""
import json

import numpy as np
import pandas as pd
import statsmodels.api as sm

from yahoo import load

TARGET = 0.60                          # 60% stocks, 40% bonds
BANDS = np.arange(0, 0.02501, 0.001)   # the paper averages 26 tolerance bands, 0% to 2.5%
PAPER_END = "2023-03-17"
AFTER = "2023-03-18"
COST_BP = 1.0                          # per side, per leg
PAPER = {"threshold": (-41.44, 11.48), "month_end": (-30.29, 8.08)}  # Table 1, column 1


def drift(weight, stock, bond):
    """Stock weight after one day of returns, with no trading."""
    grown = weight * (1 + stock)
    return grown / (grown + (1 - weight) * (1 + bond))


def signals(stock, bond):
    """How far a 60/40 fund sits from target at each close, in percentage points.

    threshold: funds that reset once they drift past a band (average of all bands)
    calendar:  a fund that resets on the last business day of the month
    """
    s, b = stock.to_numpy(), bond.to_numpy()
    month = stock.index.to_period("M")
    band_weight, month_weight = np.full(len(BANDS), TARGET), TARGET
    threshold, calendar = np.zeros(len(s)), np.zeros(len(s))
    for i in range(len(s)):
        band_weight = np.where(np.abs(band_weight - TARGET) >= BANDS, TARGET, band_weight)
        band_weight = drift(band_weight, s[i], b[i])
        threshold[i] = band_weight.mean() - TARGET
        if i and month[i] != month[i - 1]:
            month_weight = TARGET
        month_weight = drift(month_weight, s[i], b[i])
        calendar[i] = month_weight - TARGET
    return pd.Series(threshold * 100, stock.index), pd.Series(calendar * 100, stock.index)


def build(stock_name, bond_name, column):
    prices = pd.concat([load(stock_name)[column], load(bond_name)[column]], axis=1, keys=["s", "b"], sort=True).dropna()
    r = prices.pct_change().dropna()
    d = pd.DataFrame(index=r.index)
    d["threshold"], d["calendar"] = signals(r.s, r.b)
    d["today"] = (r.s - r.b) * 1e4
    d["next_day"] = d.today.shift(-1)          # the only column that looks ahead
    month = pd.Series(d.index.to_period("M").astype(str), d.index)
    d["last_week"] = (month.groupby(month).cumcount(ascending=False) < 5).astype(int)
    d["month_end"] = d.calendar * d.last_week
    gap = np.log1p(r.s - r.b).cumsum()
    medium = sum(np.sign(gap - gap.shift(n)) for n in range(11, 21)) / 10
    slow = sum(np.sign(gap - gap.shift(n)) for n in (21, 42, 63, 126, 252)) / 5
    d["momentum"] = (medium + slow) / 2
    return d


def regress(d, start=None, end=None, columns=("threshold", "calendar", "last_week", "month_end", "momentum", "today")):
    q = d.loc[start:end].dropna(subset=[*columns, "next_day"])
    fit = sm.OLS(q.next_day, sm.add_constant(q[list(columns)])).fit(cov_type="HC1")
    keep = [c for c in ("threshold", "month_end") if c in columns]
    return {"days": len(q), **{c: {"bp": round(fit.params[c], 1), "se": round(fit.bse[c], 1), "t": round(fit.tvalues[c], 2)} for c in keep}}


def strategy(d):
    """Lean against the signal: short stocks and long bonds when funds are overweight stocks."""
    position = (-d.threshold / 1.5).clip(-2, 2)
    cost = position.diff().abs() * 2 * COST_BP
    return (position * d.next_day - cost).dropna() / 1e4


def sharpe(x):
    return round(float(x.mean() / x.std() * 252 ** 0.5), 2)


def main():
    etf, futures = build("SPY", "IEF", "adj"), build("ES", "ZN", "close")
    crisis = lambda d: d[~(((d.index >= "2008-09-01") & (d.index <= "2009-06-30")) | ((d.index >= "2020-02-15") & (d.index <= "2020-05-31")))]
    out = {"paper": PAPER, "first_day": str(etf.index[0].date()), "last_day": str(etf.index[-1].date())}
    for name, d in (("etf", etf), ("futures", futures)):
        out[name] = {
            "paper_years": regress(d, None, PAPER_END),
            "after": regress(d, AFTER, None),
            "paper_years_no_crises": regress(crisis(d), None, PAPER_END),
            "alone_paper_years": regress(d, None, PAPER_END, ("threshold",)),
            "alone_after": regress(d, AFTER, None, ("threshold",)),
        }
        for label, pair in (("change_t", ("paper_years", "after")), ("alone_change_t", ("alone_paper_years", "alone_after"))):
            before, after = (out[name][k]["threshold"] for k in pair)
            out[name][label] = round((after["bp"] - before["bp"]) / (after["se"] ** 2 + before["se"] ** 2) ** 0.5, 2)
    pnl = strategy(etf)
    early, late = pnl.loc[:PAPER_END], pnl.loc[AFTER:]
    best = early.nlargest(10)
    out["strategy"] = {"share_of_profit_from_best_10_days": round(float(np.log1p(best).sum() / np.log1p(early).sum()), 2), "sharpe_2012_to_2019": sharpe(pnl.loc["2012":"2019"]), "sharpe_paper_years": sharpe(early), "sharpe_after": sharpe(late), "after_years": round(len(late) / 252, 1),
                       "after_standard_error": round((252 / len(late)) ** 0.5, 2), "by_year": {int(k): sharpe(v) for k, v in pnl.groupby(pnl.index.year) if len(v) > 100}}
    json.dump(out, open("results.json", "w"), indent=1)
    print(json.dumps(out, indent=1))
    return etf, pnl, out


if __name__ == "__main__":
    main()
