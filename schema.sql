-- UK retail collapses: who got paid?
-- One company has many claims. One claim can have many sources.

PRAGMA foreign_keys = ON;

CREATE TABLE companies (
    company_id      INTEGER PRIMARY KEY,
    name            TEXT NOT NULL UNIQUE,
    collapsed_month TEXT NOT NULL CHECK (collapsed_month GLOB '20[0-9][0-9]-[0-1][0-9]')
);

CREATE TABLE claims (
    claim_id          INTEGER PRIMARY KEY,
    company_id        INTEGER NOT NULL REFERENCES companies (company_id),
    creditor_class    TEXT NOT NULL CHECK (creditor_class IN ('secured', 'unsecured')),
    creditor_name     TEXT NOT NULL,
    linked_to_owner   TEXT NOT NULL CHECK (linked_to_owner IN ('yes', 'no', 'unknown')),
    owed_m            REAL CHECK (owed_m > 0),            -- GBP millions, NULL if not found
    recovered_m       REAL CHECK (recovered_m >= 0),      -- GBP millions, NULL if not found
    recovery_low_pct  REAL CHECK (recovery_low_pct BETWEEN 0 AND 100),   -- same as pence per GBP 1
    recovery_high_pct REAL CHECK (recovery_high_pct BETWEEN 0 AND 100),
    basis             TEXT NOT NULL CHECK (basis IN ('final', 'estimate', 'ceiling', 'missing')),
    as_of_year        INTEGER,
    notes             TEXT,
    CHECK (recovery_low_pct <= recovery_high_pct),
    UNIQUE (company_id, creditor_class, creditor_name)
);

CREATE TABLE sources (
    source_id INTEGER PRIMARY KEY,
    url       TEXT NOT NULL UNIQUE
);

CREATE TABLE claim_sources (
    claim_id  INTEGER NOT NULL REFERENCES claims (claim_id),
    source_id INTEGER NOT NULL REFERENCES sources (source_id),
    PRIMARY KEY (claim_id, source_id)
);

-- The Bank of England began raising rates in December 2021.
-- The period is worked out here, not stored, so it can never disagree with the date.
CREATE VIEW company_periods AS
SELECT company_id,
       name,
       collapsed_month,
       CASE WHEN collapsed_month < '2021-12' THEN 'before' ELSE 'after' END AS rate_period
FROM companies;
