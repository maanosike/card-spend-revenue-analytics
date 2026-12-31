-- Corporate card fintech: schema + analytical views (SQLite; portable to PostgreSQL)

DROP VIEW IF EXISTS v_company_month;
DROP VIEW IF EXISTS v_txn_revenue;
DROP TABLE IF EXISTS transactions;
DROP TABLE IF EXISTS cards;
DROP TABLE IF EXISTS companies;
DROP TABLE IF EXISTS merchant_categories;
DROP TABLE IF EXISTS plans;

CREATE TABLE plans (
    plan             TEXT PRIMARY KEY,
    monthly_fee_eur  REAL NOT NULL,
    fx_fee_rate      REAL NOT NULL
);

CREATE TABLE merchant_categories (
    category_id        INTEGER PRIMARY KEY,
    merchant_category  TEXT NOT NULL,
    interchange_rate   REAL NOT NULL
);

CREATE TABLE companies (
    company_id           INTEGER PRIMARY KEY,
    company_name         TEXT NOT NULL,
    industry             TEXT NOT NULL,
    country              TEXT NOT NULL,
    size_band            TEXT NOT NULL,
    employees            INTEGER NOT NULL,
    plan                 TEXT NOT NULL REFERENCES plans(plan),
    acquisition_channel  TEXT NOT NULL,
    signup_date          DATE NOT NULL,
    cards_issued         INTEGER NOT NULL,
    churn_date           DATE,
    status               TEXT NOT NULL CHECK (status IN ('Active', 'Churned'))
);

CREATE TABLE cards (
    card_id      INTEGER PRIMARY KEY,
    company_id   INTEGER NOT NULL REFERENCES companies(company_id),
    card_type    TEXT NOT NULL,
    issued_date  DATE NOT NULL
);

CREATE TABLE transactions (
    txn_id               INTEGER PRIMARY KEY,
    company_id           INTEGER NOT NULL REFERENCES companies(company_id),
    card_id              INTEGER NOT NULL REFERENCES cards(card_id),
    category_id          INTEGER NOT NULL REFERENCES merchant_categories(category_id),
    txn_date             DATE NOT NULL,
    amount_eur           REAL NOT NULL CHECK (amount_eur > 0),
    is_foreign_currency  INTEGER NOT NULL,
    status               TEXT NOT NULL CHECK (status IN ('Approved', 'Declined')),
    is_fraud             INTEGER NOT NULL
);
CREATE INDEX idx_tx_company_date ON transactions(company_id, txn_date);
CREATE INDEX idx_tx_category ON transactions(category_id);

-- Revenue earned on each approved, non-fraud transaction
CREATE VIEW v_txn_revenue AS
SELECT t.txn_id,
       t.company_id,
       t.card_id,
       substr(t.txn_date, 1, 7)                                   AS month,
       mc.merchant_category,
       t.amount_eur,
       t.is_foreign_currency,
       t.amount_eur * mc.interchange_rate                         AS interchange_eur,
       CASE WHEN t.is_foreign_currency = 1
            THEN t.amount_eur * p.fx_fee_rate ELSE 0 END          AS fx_fee_eur
FROM transactions t
JOIN merchant_categories mc ON mc.category_id = t.category_id
JOIN companies c            ON c.company_id = t.company_id
JOIN plans p                ON p.plan = c.plan
WHERE t.status = 'Approved' AND t.is_fraud = 0;

-- One row per company per month with spend and all three revenue streams
CREATE VIEW v_company_month AS
WITH RECURSIVE months(m) AS (
    SELECT '2025-01'
    UNION ALL
    SELECT strftime('%Y-%m', date(m || '-01', '+1 month')) FROM months WHERE m < '2026-12'
),
active_months AS (
    SELECT c.company_id, m.m AS month
    FROM companies c
    JOIN months m
      ON m.m >= substr(c.signup_date, 1, 7)
     AND (c.churn_date IS NULL OR m.m <= substr(c.churn_date, 1, 7))
),
spend AS (
    SELECT company_id, month,
           SUM(amount_eur)         AS card_spend_eur,
           COUNT(*)                AS transactions,
           COUNT(DISTINCT card_id) AS active_cards,
           SUM(interchange_eur)    AS interchange_eur,
           SUM(fx_fee_eur)         AS fx_fee_eur
    FROM v_txn_revenue
    GROUP BY company_id, month
)
SELECT a.company_id,
       a.month,
       c.plan, c.industry, c.size_band, c.country, c.acquisition_channel,
       COALESCE(s.card_spend_eur, 0)   AS card_spend_eur,
       COALESCE(s.transactions, 0)     AS transactions,
       COALESCE(s.active_cards, 0)     AS active_cards,
       c.cards_issued,
       COALESCE(s.interchange_eur, 0)  AS interchange_eur,
       COALESCE(s.fx_fee_eur, 0)       AS fx_fee_eur,
       p.monthly_fee_eur               AS subscription_eur,
       COALESCE(s.interchange_eur, 0) + COALESCE(s.fx_fee_eur, 0) + p.monthly_fee_eur AS total_revenue_eur
FROM active_months a
JOIN companies c ON c.company_id = a.company_id
JOIN plans p     ON p.plan = c.plan
LEFT JOIN spend s ON s.company_id = a.company_id AND s.month = a.month;
