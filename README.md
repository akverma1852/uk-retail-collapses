# UK retail collapses: who got paid?

When a UK retailer collapses, how much do its banks get back, and how much do its suppliers and other unsecured creditors get? This project collects the figures for 20 collapses between 2018 and 2024.

**Data as of December 2026.** 19 of the 20 companies have a payout figure. Five are final payouts, 11 are estimates and three are ceilings worked out here. Some administrations are still running, so the estimates can change.

## Findings

- In 13 of the 19 companies with a payout figure, unsecured creditors were due 4p or less per £1, even on the high estimate. The median high estimate is about 1p.
- Payouts look higher after interest rates began rising in December 2021: the median high estimate is 13p, against 0.75p before. **This result is fragile.** The p-value is 0.007 to 0.050 with every company included. Without Studio Retail and McColl's it is 0.060 to 0.171, and the later median falls to 2.3p.
- Seven of the nine later figures are estimates, against four of the ten earlier ones. Nothing here shows that higher rates caused higher payouts.
- Lenders linked to the owner recovered less on average than outside lenders, but a figure was found for only five of them. The one that recovered everything, at Cath Kidston, mostly did so by using its debt to buy the business back.

## Run it

You need Python 3.8 or later. Only the chart needs an extra package: `pip install matplotlib`.

```
python build_database.py
python run_analysis.py
python risk_model.py
python default_model.py
python make_chart.py   # needs matplotlib
```

## How the database is designed

| Table | One row is | Why it is separate |
|---|---|---|
| `companies` | one collapse | A company has many claims |
| `claims` | one creditor or creditor group | Banks and suppliers are paid different amounts |
| `sources` | one web page or filing | One report often supports several figures |
| `claim_sources` | one link between a claim and a source | A claim can have several sources |

`company_periods` is a view. It works out whether a collapse came before or after December 2021 from its date, so the label is never stored twice.

## What each figure is based on

| `basis` | Meaning |
|---|---|
| `final` | The administrator or a news report says the money was paid |
| `estimate` | The payout was expected, not confirmed |
| `ceiling` | Calculated here: the most that could be paid |
| `missing` | No usable figure found yet |

## The risk model

`risk_model.py` asks how far a small sample can be trusted.

- **Bootstrap:** gives a 95% range for the typical payout, covering both the small sample and the gap between low and high estimates.
- **Wilson interval:** gives a 95% range for how often the payout is 5p or less.
- **Exact permutation test:** tries all 92,378 ways to split the 19 companies into two groups, to see whether the before and after gap could be luck. It then repeats the test without Studio Retail and McColl's.
- **Leave one out:** shows how much a single company moves the average.

## Could you have seen it coming? An idea that failed

Joules reported GBP 141.8m of retained earnings beside a GBP 125.8m negative merger reserve. Netting the two off moved its Altman Z'' score from "safe" to "distress", about 18 months before it collapsed. `default_model.py` tests whether that adjustment works on other retailers.

**It does not.**

![Scores before and after the adjustment](chart.png)

| Company | Outcome | As reported | Reserve adjusted |
|---|---|---|---|
| Joules | failed | 2.95 safe | 0.59 distress |
| McColl's | failed | -0.98 distress | -0.98 distress |
| Studio Retail | failed | 4.04 safe | 4.04 safe |
| Superdry | failed | -0.89 distress | -3.62 distress |
| Debenhams | failed | -2.55 distress | -2.55 distress |
| Next | survived | 4.98 safe | 3.73 safe |
| Dunelm | survived | 3.76 safe | 3.76 safe |
| Halfords | survived | 1.64 grey | 1.64 grey |
| Pets at Home | survived | 4.04 safe | 3.55 safe |
| B&M | survived | 1.91 grey | -0.01 **distress** |
| Moonpig | survived | 14.86 safe | -8.24 **distress** |

| | Failures flagged | Survivors wrongly flagged |
|---|---|---|
| As reported | 3 of 5 | 0 of 6 |
| Reserve adjusted | 4 of 5 | 2 of 6 |

The adjustment found one more failure, Joules, which is where the idea came from. It also wrongly flagged two healthy companies.

**What does hold up:** reserves created by restructuring can move this score a long way without any change in the business. Moonpig's moved by 23 points. So check where retained earnings came from before relying on the score for a UK group.

**Why did both versions miss Studio Retail?** It reported GBP 41.7m of profit before tax for the year to March 2021 and failed 11 months later. A score built on annual accounts cannot see a problem that develops after they are published.

**Limits of this test**

- Eleven companies, chosen by hand. B&M and Moonpig were added on purpose as hard cases, so 2 of 6 is not a typical error rate.
- Studio Retail uses profit before tax, because its operating profit was not found.
- Pets at Home uses 2021 figures as restated a year later.
- Superdry restructured to avoid insolvency and left the stock market in July 2024. It did not enter administration.
- Made.com and Bonmarche were also chosen, but full accounts were not found.

The Merton model runs only for Joules. Its 2-year chance of default ranges from 0% to 47%, depending on which volatility in the annual report is used.

## Limits

- Missing figures affect the comparisons. For example, Santander was not repaid in full at Poundworld, but the amount is unknown, so it is left out of queries 2 and 4. That makes outside lenders look safer than they were.
- Some totals include debt owed to linked companies, especially Homebase and Carpetright.
- Some figures cover one company in a group, not the whole group. Studio Retail's payout is for the parent company only, with about £1.6m of claims.
- Toys R Us: £265.3m owed is worked out from £2.76m paid at 1.04p. The same report says £936.9m of claims were agreed, which does not match that rate.
- Joules: 13p has been paid. The 30p high figure is what the liquidators expect in total.
- M&Co's payout comes from news reports quoting the administrators, not from the filing itself.
- Paperchase is still an estimate, because the final report is password-protected. No payout figure was found for Laura Ashley.
- The 20 companies were chosen by hand, so they do not represent all UK retail failures.
