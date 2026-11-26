"""Reliability diagram (log-log) for cached val score files, both label levels.

Usage: plot_calibration.py OUT_STEM [label[@color_slot[@train_rate@target_rate]]=path[,path...] ...]
Several paths for one label (e.g. 3 seeds) are pooled. With train_rate/target_rate, p is corrected for the class balance
(prior shift, no labels of the target review): logit(p) + logit(target_rate) - logit(train_rate); drawn solid, the
uncorrected curve of the same color dashed. Bins hold equal numbers of records (deciles of the pooled
records ordered by p, as Jo et al. 2026), plus the top 1% split off so the region where the includes sit is resolved.
Observed rate per bin uses the Jeffreys estimate (k+0.5)/(n+1) so a bin without includes stays on the log axis;
band = 95% Wilson interval; hollow marker = bin without includes. Axes are log-log because inclusion rates are ~1%.
"""
import sys, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

COLORS = ["#2a78d6", "#eb6834", "#1baf7a", "#e87ba4"]  # dataviz reference categorical slots 1, 2, 3, 5
QUANTILES = [0, .1, .2, .3, .4, .5, .6, .7, .8, .9, .99, 1]

def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h

def curve(p, y):
    order = np.argsort(p, kind="stable")
    cuts = (np.array(QUANTILES) * len(p)).round().astype(int)
    out = []
    for a, b in zip(cuts[:-1], cuts[1:]):
        i = order[a:b]; n, pos = len(i), y[i].sum()
        lo, hi = wilson(pos, n)
        out.append((p[i].mean(), (pos + .5) / (n + 1), lo, hi, n, pos))
    return np.array(out)

def main():
    stem, specs = sys.argv[1], sys.argv[2:]
    runs = []
    for k, s in enumerate(specs):
        head, paths = s.split("=", 1)
        name, *opt = head.split("@")
        df = pd.concat([pd.read_json(x, lines=True) for x in paths.split(",")])
        slot = int(opt[0]) if opt else k
        if len(opt) == 3:
            tr, tg = float(opt[1]), float(opt[2])
            lg = lambda x: np.log(x / (1 - x))
            z = lg(np.clip(df.p.to_numpy(float), 1e-7, 1 - 1e-7)) + lg(tg) - lg(tr)
            runs.append((name, df.assign(p=1 / (1 + np.exp(-z))), slot, "-"))
        else:
            runs.append((name, df, slot, (0, (3, 2)) if len(opt) == 1 else "-"))
    plt.rcParams.update({"font.size": 8, "axes.edgecolor": "#888", "axes.linewidth": .6,
                         "xtick.color": "#555", "ytick.color": "#555", "pdf.fonttype": 42})
    fig, axes = plt.subplots(1, 2, figsize=(6.3, 3.0), sharey=True, constrained_layout=True)
    for ax, (lvl, title) in zip(axes, [("abstract", "Abstract-level labels"), ("final", "Content-level labels")]):
        ax.plot([1e-5, 1], [1e-5, 1], color="#999", lw=1, ls=(0, (4, 3)), zorder=1)
        for name, df, i, ls in runs:
            d = df.dropna(subset=[f"label_{lvl}"])
            c = curve(d.p.to_numpy(float), d[f"label_{lvl}"].to_numpy(float))
            ax.fill_between(c[:, 0], np.maximum(c[:, 2], 3e-5), c[:, 3], color=COLORS[i], alpha=.10, lw=0, zorder=2)
            ax.plot(c[:, 0], c[:, 1], color=COLORS[i], lw=2 if ls == "-" else 1.3, ls=ls, label=name, zorder=3)
            z = c[:, 5] == 0  # bins without includes: hollow (the point is the Jeffreys floor, not a rate)
            ax.plot(c[~z, 0], c[~z, 1], "o", color=COLORS[i], ms=4, mec="white", mew=1, zorder=4)
            ax.plot(c[z, 0], c[z, 1], "o", color="white", ms=4, mec=COLORS[i], mew=1.2, zorder=4)
        ax.set(xscale="log", yscale="log", xlim=(1e-4, 1), ylim=(3e-5, 1), title=title,
               xlabel="Mean predicted probability (bin of equal size)")
        ax.set_title(title, fontsize=8.5, color="#222")
        ax.grid(True, which="major", color="#e6e6e6", lw=.6); ax.set_axisbelow(True)
        for s in ("top", "right"): ax.spines[s].set_visible(False)
        ax.text(3e-3, 4.2e-3, "perfect calibration", rotation=29, color="#888", fontsize=7, rotation_mode="anchor")
    axes[0].set_ylabel("Observed inclusion rate in bin")
    axes[0].legend(frameon=False, fontsize=7, loc="upper left")
    for ext in ("pdf", "png"):
        fig.savefig(f"{stem}.{ext}", dpi=200)
    print("wrote", stem + ".{pdf,png}")

if __name__ == "__main__":
    main()
