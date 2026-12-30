# Do stocks dip after big funds have to sell?

By Leonardo Turetta

Funds that hold 60% stocks and 40% bonds must sell stocks after stocks do well, to get back to 60. A 2025 paper by Harvey, Mazzoleni and Melone says this is so predictable that it costs investors about $16 billion a year. I rebuilt their test from free data, then ran it on the days after their data ends.

**Result: the pattern rebuilds on their years. In the 3.8 years since, I can't find it.**

![Effect size in the paper, in my rebuild, and after the paper](charts/effect.png)

## What I found

| Next-day effect, per point overweight in stocks | Basis points | t-stat |
|---|---|---|
| The paper, 1997 to Mar 2023 | -41 | -3.6 |
| My rebuild with ETFs, 2003 to Mar 2023 | -56 | -4.2 |
| My rebuild with futures, 2001 to Mar 2023 | -53 | -4.0 |
| ETFs, Mar 2023 to Dec 2026 | +14 | 0.5 |
| Futures, Mar 2023 to Dec 2026 | +31 | 1.0 |

**It leaned on crises.** Trading against the signal gave a Sharpe ratio of 0.88 in the paper's years, after costs. Ten days made half of that profit. From 2012 to 2019 the Sharpe ratio was zero, and since the paper's data ends it is -0.06.

![Growth of the strategy](charts/strategy.png)

**It isn't dead for certain.** With momentum and the month-end signal included, the change since 2023 is larger than chance would usually give (t = 2.2). Using the main signal alone, it isn't (t = 0.9), and the next days still line up in the same order. Four quiet years are too few to settle it.

![Next-day returns by fund position](charts/groups.png)

## How it works

1. Follow a 60/40 fund day by day and record how far it drifts from 60% stocks.
2. Do that for 26 funds that reset at different tolerance bands and average them. Do it again for a fund that resets each month-end.
3. Ask whether today's drift predicts tomorrow's stock return minus bond return, holding momentum and today's return fixed.

Every signal uses prices up to today's close only. A test changes future prices and checks that past signals stay the same.

## What to be careful about

- My ETF data starts in 2002, so I can't check the paper's first five years.
- I left out the paper's volatility and economy controls. They barely change its own result.
- The strategy is my simplified version. It trades one of the two signals, with 1 basis point of cost per side on each leg.
- The futures prices are Yahoo's joined-up series, which jump a little when contracts roll.

## Run it

```bash
pip install -r requirements.txt
python fetch.py    # download prices
python charts.py   # run the study, save results.json and the charts
pytest             # 6 tests
```

Paper: Harvey, Mazzoleni and Melone, [*The Unintended Consequences of Rebalancing*](https://www.nber.org/papers/w33554), NBER working paper 33554.
