-- Run after build_database.py:  sqlite3 -header -column retail_collapses.db < analysis.sql

-- Q1. Who paid unsecured creditors the most? (JOIN + window function)
SELECT RANK() OVER (ORDER BY c.recovery_high_pct DESC) AS place,
       p.name,
       p.rate_period,
       c.recovery_low_pct  AS low_p,
       c.recovery_high_pct AS high_p,
       c.basis
FROM claims c
JOIN company_periods p USING (company_id)
WHERE c.creditor_class = 'unsecured'
  AND c.recovery_high_pct IS NOT NULL
ORDER BY place, p.name;

-- Q2. How big is the gap between outside lenders and unsecured creditors? (CTEs)
WITH lenders AS (
    SELECT company_id, MIN(recovery_low_pct) AS lender_pct
    FROM claims
    WHERE creditor_class = 'secured'
      AND linked_to_owner = 'no'
      AND recovery_low_pct IS NOT NULL
    GROUP BY company_id
),
suppliers AS (
    SELECT company_id, recovery_high_pct AS supplier_pct
    FROM claims
    WHERE creditor_class = 'unsecured'
      AND recovery_high_pct IS NOT NULL
)
SELECT co.name,
       l.lender_pct,
       s.supplier_pct,
       ROUND(l.lender_pct - s.supplier_pct, 1) AS gap
FROM lenders l
JOIN suppliers s USING (company_id)
JOIN companies co USING (company_id)
ORDER BY gap DESC;

-- Q3. Did payouts change after rates rose? Median, because one big value distorts an average.
WITH ranked AS (
    SELECT p.rate_period,
           c.recovery_high_pct AS pct,
           ROW_NUMBER() OVER (PARTITION BY p.rate_period ORDER BY c.recovery_high_pct) AS rn,
           COUNT(*)     OVER (PARTITION BY p.rate_period) AS n
    FROM claims c
    JOIN company_periods p USING (company_id)
    WHERE c.creditor_class = 'unsecured'
      AND c.recovery_high_pct IS NOT NULL
)
SELECT rate_period,
       MAX(n) AS companies,
       ROUND(AVG(pct), 2) AS median_high_p
FROM ranked
WHERE rn IN ((n + 1) / 2, (n + 2) / 2)
GROUP BY rate_period
ORDER BY rate_period DESC;

-- Q4. Do lenders linked to the owner do worse than outside lenders?
SELECT linked_to_owner,
       COUNT(*) AS lenders_with_a_figure,
       SUM(recovery_low_pct = 100) AS full_recovery_paid_or_expected,
       ROUND(AVG(recovery_low_pct), 1) AS average_pct
FROM claims
WHERE creditor_class = 'secured'
  AND recovery_low_pct IS NOT NULL
GROUP BY linked_to_owner
ORDER BY linked_to_owner;

-- Q5. How far can we trust the data?
SELECT creditor_class,
       basis,
       COUNT(*) AS claims
FROM claims
GROUP BY creditor_class, basis
ORDER BY creditor_class, claims DESC;
