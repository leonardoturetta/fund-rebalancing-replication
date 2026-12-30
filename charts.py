"""Draw the README charts."""
import numpy as np

from study import AFTER, PAPER_END, main
from style import BLUE, INK, MUTED, ORANGE, figure, save

etf, pnl, out = main()
SOURCE = "Data: Yahoo Finance (SPY, IEF, ES, ZN). Paper: Harvey, Mazzoleni and Melone, NBER 33554."

rows = [("The paper, 1997 to Mar 2023", *out["paper"]["threshold"])]
for label, key, part in (("My rebuild, ETFs, 2003 to Mar 2023", "etf", "paper_years"), ("My rebuild, futures, 2001 to Mar 2023", "futures", "paper_years"),
                         ("ETFs, Mar 2023 to Dec 2026", "etf", "after"), ("Futures, Mar 2023 to Dec 2026", "futures", "after")):
    rows.append((label, out[key][part]["threshold"]["bp"], out[key][part]["threshold"]["se"]))
fig, ax = figure("The pattern rebuilds, then stops showing up", "Next-day stock return minus bond return, in basis points, for each point funds are overweight stocks")
fig.subplots_adjust(left=0.36)
for i, (label, value, se) in enumerate(rows):
    color = BLUE if i < 3 else ORANGE
    ax.plot([value - 1.96 * se, value + 1.96 * se], [-i, -i], color=color, lw=2, solid_capstyle="round")
    ax.plot(value, -i, "o", ms=11, color=color, mec="white", mew=2)
    ax.text(value, -i + 0.22, f"{value:+.0f}", ha="center", color=INK, fontweight="bold")
ax.axvline(0, color=MUTED, lw=1.5, ls=(0, (6, 4)))
ax.set_yticks([-i for i in range(5)], [r[0] for r in rows])
ax.tick_params(axis="y", labelcolor=INK)
ax.set_ylim(-4.6, 0.7)
ax.grid(axis="x")
ax.set_xlabel("Basis points (lines show the 95% range)")
save(fig, "effect", SOURCE)

growth = 100 * np.exp(np.log1p(pnl).cumsum())
fig, ax = figure("Half the profit came from ten days, and none since the paper", "Growth of 100, leaning against the signal, after trading costs (log scale)")
ax.plot(growth.loc[:PAPER_END], color=BLUE, lw=2)
ax.plot(growth.loc[PAPER_END:], color=ORANGE, lw=2)
ax.set_yscale("log")
ticks = [100, 200, 400, 800]
ax.set_yticks(ticks, [str(t) for t in ticks])
ax.minorticks_off()
ax.grid(axis="y")
top = growth.max()
s = out["strategy"]
ax.text(growth.index[int(len(growth) * 0.30)], top * 0.95, f"Paper's years\nSharpe ratio {s['sharpe_paper_years']}", color=INK, va="top")
ax.text(growth.loc[AFTER:].index[60], growth.loc[AFTER:].min() * 0.62, f"After the paper\nSharpe ratio {s['sharpe_after']}", color=INK, va="top")
save(fig, "strategy", SOURCE + " Costs: 1 bp per side on each leg.")

d = etf.dropna(subset=["next_day"]).copy()
edges = d.loc[:PAPER_END].threshold.quantile([0.2, 0.4, 0.6, 0.8]).to_list()
d["group"] = np.digitize(d.threshold, edges)
fig, ax = figure("Stocks did best the day after funds were most short of them", "Average next-day stock return minus bond return, in basis points, by how far funds were from their stock target")
for k, (part, color, name) in enumerate(((d.loc[:PAPER_END], BLUE, "Paper's years"), (d.loc[AFTER:], ORANGE, "After the paper"))):
    g = part.groupby("group").next_day.agg(["mean", "sem"])
    x = np.arange(5) + (k - 0.5) * 0.3
    ax.errorbar(x, g["mean"], yerr=1.96 * g["sem"], fmt="o", ms=9, color=color, mec="white", mew=1.5, elinewidth=2, label=name)
ax.axhline(0, color=MUTED, lw=1)
ax.set_xticks(range(5), [f"{abs(v):.1f} points\n{'under' if v < 0 else 'over'} target" for v in d.groupby("group").threshold.mean()])
ax.grid(axis="y")
ax.legend(frameon=False, loc="upper right")
save(fig, "groups", SOURCE + " Lines show the 95% range.")
