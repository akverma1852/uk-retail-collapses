"""How much does an unsecured creditor lose when a UK retailer collapses,
and how sure can we be with only a small number of cases?

Run:  python risk_model.py   (after build_database.py)
Needs only Python's standard library.
"""
import random
import sqlite3
from itertools import combinations
from math import sqrt
from pathlib import Path
from statistics import mean, median

DB = Path(__file__).parent / "retail_collapses.db"
DRAWS = 20_000
SEED = 2026  # fixed, so everyone who runs this gets the same answer


def load_payouts():
    """Return (name, period, low, high) for each company with a payout figure."""
    con = sqlite3.connect(DB)
    rows = con.execute(
        """SELECT p.name, p.rate_period, c.recovery_low_pct, c.recovery_high_pct
           FROM claims c JOIN company_periods p USING (company_id)
           WHERE c.creditor_class = 'unsecured'
             AND c.recovery_high_pct IS NOT NULL
           ORDER BY p.company_id"""
    ).fetchall()
    con.close()
    return rows


def wilson_interval(hits, n, z=1.96):
    """95% range for a share. Safer than the usual formula when n is small."""
    share = hits / n
    centre = (share + z**2 / (2 * n)) / (1 + z**2 / n)
    margin = z * sqrt(share * (1 - share) / n + z**2 / (4 * n**2)) / (1 + z**2 / n)
    return centre - margin, centre + margin


def bootstrap_median(rows, rng):
    """95% range for the typical payout.

    Each draw picks companies at random with replacement, then picks a payout
    between that company's low and high estimate. So the range covers both the
    small sample and our uncertainty about each figure.
    """
    results = []
    for _ in range(DRAWS):
        sample = rng.choices(rows, k=len(rows))
        results.append(median(rng.uniform(low, high) for _, _, low, high in sample))
    results.sort()
    return results[int(0.025 * DRAWS)], results[int(0.975 * DRAWS)]


def permutation_test(before, after):
    """Could the before/after gap be luck?

    If the period made no difference, the labels are interchangeable. So try
    every possible way to split the companies into two groups, and count how
    often the gap in medians is at least as big as the real one.
    """
    pooled = before + after
    real_gap = median(after) - median(before)
    extreme = total = 0
    for chosen in combinations(range(len(pooled)), len(before)):
        chosen = set(chosen)
        group_a = [v for i, v in enumerate(pooled) if i in chosen]
        group_b = [v for i, v in enumerate(pooled) if i not in chosen]
        extreme += abs(median(group_b) - median(group_a)) >= abs(real_gap) - 1e-12
        total += 1
    return real_gap, extreme / total


def main():
    rows = load_payouts()
    rng = random.Random(SEED)
    highs = [high for *_, high in rows]
    mids = [(low + high) / 2 for _, _, low, high in rows]

    print(f"1. LOSS IF A RETAILER COLLAPSES ({len(rows)} companies)")
    print(f"   Typical payout (median of midpoints): {median(mids):.1f}p per GBP 1")
    print(f"   Average payout (mean of midpoints):   {mean(mids):.1f}p per GBP 1")
    low, high = bootstrap_median(rows, rng)
    print(f"   95% range for the typical payout:     {low:.1f}p to {high:.1f}p")

    hits = sum(h <= 5 for h in highs)
    low, high = wilson_interval(hits, len(highs))
    print(f"\n2. HOW OFTEN IS THE PAYOUT 5p OR LESS?")
    print(f"   {hits} of {len(highs)} = {hits / len(highs):.0%}  (95% range {low:.0%} to {high:.0%})")

    print("\n3. BEFORE AND AFTER RATES ROSE: REAL OR LUCK?")
    print("   p-value of the gap in medians. Below 0.05 would be hard to call luck.")
    print(f"   {'companies used':36} {'low':>6} {'mid':>6} {'high':>6}")
    # Studio Retail covers a parent company with only GBP 1.6m of claims.
    # McColl's is by far the highest payout. Does the gap survive without them?
    for left_out in ((), ("Studio Retail",), ("McColl's",), ("Studio Retail", "McColl's")):
        kept = [r for r in rows if r[0] not in left_out]
        p_values = []
        for value in (lambda r: r[2], lambda r: (r[2] + r[3]) / 2, lambda r: r[3]):
            before = [value(r) for r in kept if r[1] == "before"]
            after = [value(r) for r in kept if r[1] == "after"]
            p_values.append(permutation_test(before, after)[1])
        label = "without " + " and ".join(left_out) if left_out else f"all {len(kept)}"
        print(f"   {label:36} " + " ".join(f"{p:6.3f}" for p in p_values))

    print("\n4. DOES ONE COMPANY DRIVE THE AVERAGE?")
    full = mean(mids)
    shifts = sorted(
        ((mean(m for j, m in enumerate(mids) if j != i), rows[i][0]) for i in range(len(rows))),
        key=lambda item: -abs(item[0] - full),
    )
    for without, name in shifts[:3]:
        print(f"   Without {name:17} average goes from {full:.1f}p to {without:.1f}p")


if __name__ == "__main__":
    main()
