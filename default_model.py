"""Could you have seen it coming? Two default models, using only the last
annual report published before the collapse.

1. Merton (1974): treats shares as a call option on the company's assets.
2. Altman Z'': a score built from four balance sheet ratios.

Run:  python default_model.py
Needs only Python's standard library.
"""
import csv
from math import exp, log, sqrt
from pathlib import Path
from statistics import NormalDist

INPUTS = Path(__file__).parent / "data" / "model_inputs.csv"
N = NormalDist().cdf


def d1_d2(assets, debt, rate, vol, years):
    d1 = (log(assets / debt) + (rate + vol**2 / 2) * years) / (vol * sqrt(years))
    return d1, d1 - vol * sqrt(years)


def equity_value(assets, debt, rate, vol, years):
    """Black-Scholes value of the shares, seen as a call option on the assets."""
    d1, d2 = d1_d2(assets, debt, rate, vol, years)
    return assets * N(d1) - debt * exp(-rate * years) * N(d2)


def bisect(function, low, high, steps=200):
    """Find where a rising function crosses zero."""
    for _ in range(steps):
        middle = (low + high) / 2
        if function(middle) < 0:
            low = middle
        else:
            high = middle
    return (low + high) / 2


def solve_merton(equity, equity_vol, debt, rate, years):
    """Find the hidden asset value and asset volatility.

    We can see the share value and its volatility, but not the assets behind
    them. Two equations link them:
        equity              = call option value of the assets
        equity_vol * equity = N(d1) * asset_vol * assets
    """

    def assets_for(asset_vol):
        return bisect(
            lambda a: equity_value(a, debt, rate, asset_vol, years) - equity,
            equity,
            equity + debt,
        )

    def vol_error(asset_vol):
        assets = assets_for(asset_vol)
        d1, _ = d1_d2(assets, debt, rate, asset_vol, years)
        return N(d1) * asset_vol * assets / equity - equity_vol

    asset_vol = bisect(vol_error, 1e-4, equity_vol)
    return assets_for(asset_vol), asset_vol


def default_probability(equity, equity_vol, debt, rate, years):
    assets, asset_vol = solve_merton(equity, equity_vol, debt, rate, years)
    _, distance = d1_d2(assets, debt, rate, asset_vol, years)
    return N(-distance), distance


def altman_z(row, retained_earnings):
    """Altman Z'' for non-manufacturers. Below 1.1 is distress, above 2.6 is safe."""
    assets, debts = row["total_assets_m"], row["total_liabilities_m"]
    working_capital = row["current_assets_m"] - row["current_liabilities_m"]
    return (
        6.56 * working_capital / assets
        + 3.26 * retained_earnings / assets
        + 6.72 * row["ebit_m"] / assets
        + 1.05 * row["equity_m"] / debts
    )


def zone(score):
    return "DISTRESS" if score < 1.1 else "SAFE" if score > 2.6 else "GREY"


def check_solver():
    """Start from known assets, work out the shares, then solve back again."""
    for assets, vol, debt, rate, years in (
        (150, 0.25, 100, 0.01, 1),
        (110, 0.40, 100, 0.03, 2),
        (500, 0.60, 120, 0.005, 3),
    ):
        equity = equity_value(assets, debt, rate, vol, years)
        d1, _ = d1_d2(assets, debt, rate, vol, years)
        found_assets, found_vol = solve_merton(
            equity, N(d1) * vol * assets / equity, debt, rate, years
        )
        assert abs(found_assets - assets) < 1e-5 and abs(found_vol - vol) < 1e-7
    print("Solver check passed: it recovers known answers.")


def load_inputs():
    numbers = {"share_price_gbp", "shares_m", "risk_free_pct"}
    with open(INPUTS, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            yield {
                k: (float(v) if v else None) if k in numbers or k.endswith("_m") else v
                for k, v in row.items()
            }


def print_merton(row):
    equity = row["share_price_gbp"] * row["shares_m"]
    debt = row["total_liabilities_m"]
    rate = row["risk_free_pct"] / 100
    print(f"\n{row['company']}: market value GBP {equity:.1f}m, total liabilities GBP {debt:.1f}m")
    print("  Share volatility    1 year    2 years    3 years")
    for vol in row["volatilities_pct"].split():
        chances = [
            default_probability(equity, float(vol) / 100, debt, rate, years)[0]
            for years in (1, 2, 3)
        ]
        print(f"  {vol + '%':16}" + "".join(f"{chance:>10.1%}" for chance in chances))


def main():
    check_solver()
    rows = list(load_inputs())

    print("\nMERTON CHANCE OF DEFAULT (companies with share data)")
    for row in rows:
        if row["share_price_gbp"]:
            print_merton(row)

    print("\nALTMAN Z'' (below 1.1 distress, above 2.6 safe)\n")
    print(f"  {'Company':15}{'Outcome':11}{'As reported':>18}{'Reserve adjusted':>20}")
    flagged = {}
    for row in rows:
        reported = row["retained_earnings_m"]
        scores = [altman_z(row, reported), altman_z(row, reported + row["merger_reserve_m"])]
        cells = [f"{score:.2f} {zone(score)}" for score in scores]
        print(f"  {row['company']:15}{row['outcome']:11}{cells[0]:>18}{cells[1]:>20}")
        for version, score in zip(("as reported", "reserve adjusted"), scores):
            flagged.setdefault((version, row["outcome"]), []).append(zone(score) == "DISTRESS")

    print("\nHOW MANY WERE FLAGGED AS DISTRESS?")
    for (version, outcome), hits in flagged.items():
        print(f"  {version:18}{outcome:11}{sum(hits)} of {len(hits)}")


if __name__ == "__main__":
    main()
