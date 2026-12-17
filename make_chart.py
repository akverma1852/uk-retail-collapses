"""Draw the chart for the post: both scores for every retailer.

Run:  python make_chart.py   (needs matplotlib: pip install matplotlib)
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.lines import Line2D

from default_model import altman_z, load_inputs

INK, MUTED, GRID = "#191919", "#666666", "#e4e4e4"
ADJUSTED, FALSE_ALARM = "#257de0", "#f47230"
DISTRESS = 1.1
OUT = Path(__file__).parent / "chart.png"

installed = {font.name for font in font_manager.fontManager.ttflist}
plt.rcParams["font.family"] = next(
    (name for name in ("Inter", "Arial", "Helvetica") if name in installed), "DejaVu Sans")


def scored(outcome):
    rows = []
    for row in load_inputs():
        if row["outcome"] == outcome:
            reported = row["retained_earnings_m"]
            rows.append((row["company"], altman_z(row, reported),
                         altman_z(row, reported + row["merger_reserve_m"])))
    return sorted(rows, key=lambda r: r[2])


def main():
    fig = plt.figure(figsize=(7.2, 9), dpi=150, facecolor="white")
    ax = fig.add_axes([0.205, 0.158, 0.745, 0.592])

    groups = [("FAILED", scored("failed")), ("SURVIVED", scored("survived"))]
    y, ticks, names = 0, [], []
    for title, rows in groups:
        ax.text(-0.208, y, title, transform=ax.get_yaxis_transform(), fontsize=10,
                fontweight="bold", color=MUTED, va="center")
        y += 1
        for name, before, after in rows:
            wrong = title == "SURVIVED" and after < DISTRESS
            color = FALSE_ALARM if wrong else ADJUSTED
            if abs(after - before) > 0.6:
                ax.plot([before, after], [y, y], color=color, lw=2, alpha=0.45, zorder=2)
            ax.scatter(after, y, s=62, color=color, lw=0, zorder=4)
            ax.scatter(before, y, s=165, facecolor="white", edgecolor=INK, lw=1.6, zorder=3)
            if wrong:
                ax.text(after - 0.15, y - 0.4, "Wrong: still trading",
                        ha="left" if after < -5 else "right", fontsize=9.5,
                        fontweight="bold", color=INK)
            ticks.append(y)
            names.append(name)
            y += 1
        y += 0.5

    ax.axvspan(-11, DISTRESS, color="#f3f3f3", zorder=0, lw=0)
    ax.axvline(DISTRESS, color=MUTED, lw=1, zorder=1)
    ax.text(DISTRESS - 0.3, -0.75, "\u2190 Distress", ha="right", fontsize=10, color=MUTED)
    ax.text(DISTRESS + 0.3, -0.75, "Not flagged \u2192", ha="left", fontsize=10, color=MUTED)

    ax.set_xlim(-11, 17)
    ax.set_ylim(y - 0.7, -0.4)
    ax.set_yticks(ticks, names, fontsize=11.5, color=INK)
    ax.set_xticks(range(-10, 16, 5))
    ax.tick_params(axis="x", labelsize=10, colors=MUTED, length=0, pad=6)
    ax.tick_params(axis="y", length=0, pad=8)
    ax.grid(axis="x", color=GRID, lw=0.8, zorder=0)
    ax.set_axisbelow(True)
    ax.spines[:].set_visible(False)
    ax.set_xlabel("Altman Z'' score", fontsize=10, color=MUTED, labelpad=8)

    fig.text(0.05, 0.945, "My fix caught one more failure", fontsize=21,
             fontweight="bold", color=INK)
    fig.text(0.05, 0.905, "and wrongly flagged two healthy retailers", fontsize=21,
             fontweight="bold", color=INK)
    fig.text(0.05, 0.868, "Bankruptcy score before and after adjusting for merger reserves",
             fontsize=11.5, color=MUTED)

    def dot(face, edge, size, label):
        return Line2D([], [], marker="o", ls="", markerfacecolor=face,
                      markeredgecolor=edge, markersize=size, label=label)

    fig.legend(
        handles=[dot("white", INK, 11, "Standard score"),
                 dot(ADJUSTED, "none", 8, "Adjusted score"),
                 dot(FALSE_ALARM, "none", 8, "Adjusted, false alarm")],
        loc="upper left", bbox_to_anchor=(0.028, 0.855), ncol=3, frameon=False,
        fontsize=10.5, labelcolor=INK, handletextpad=0.3, columnspacing=1.4)

    fig.text(0.05, 0.02,
             "Accounts dated before each failure, or 2021 for survivors. Superdry restructured to avoid insolvency.\n"
             "Eleven retailers chosen by hand; B&M and Moonpig picked as hard tests. Studio Retail uses profit before\n"
             "tax because operating profit was not found. Source: company accounts.",
             fontsize=8, color=MUTED, linespacing=1.5)
    fig.savefig(OUT)
    print(f"Saved {OUT.name}")


if __name__ == "__main__":
    main()
