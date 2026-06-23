-- PostgreSQL Star Schema Definition for Nifty 100 Financial Intelligence Platform

-- Drop tables if they exist (in reverse dependency order)
DROP TABLE IF EXISTS fact_documents CASCADE;
DROP TABLE IF EXISTS fact_pros_cons CASCADE;
DROP TABLE IF EXISTS fact_ml_scores CASCADE;
DROP TABLE IF EXISTS fact_analysis CASCADE;
DROP TABLE IF EXISTS fact_cash_flow CASCADE;
DROP TABLE IF EXISTS fact_balance_sheet CASCADE;
DROP TABLE IF EXISTS fact_profit_loss CASCADE;
DROP TABLE IF EXISTS dim_health_label CASCADE;
DROP TABLE IF EXISTS dim_sector CASCADE;
DROP TABLE IF EXISTS dim_year CASCADE;
DROP TABLE IF EXISTS dim_company CASCADE;

-- -----------------------------------------------------
-- DIMENSION TABLES
-- -----------------------------------------------------

-- 1. dim_company
CREATE TABLE dim_company (
    symbol VARCHAR(20) PRIMARY KEY,
    company_name VARCHAR(255) NOT NULL,
    sector VARCHAR(100) NOT NULL,
    sub_sector VARCHAR(100),
    company_logo TEXT,
    website TEXT,
    nse_url TEXT,
    bse_url TEXT,
    face_value NUMERIC(15, 2),
    book_value NUMERIC(15, 2),
    about_company TEXT
);

-- 2. dim_year
CREATE TABLE dim_year (
    year_id INT PRIMARY KEY,
    year_label VARCHAR(50) NOT NULL UNIQUE,
    fiscal_year INT NOT NULL,
    quarter VARCHAR(10) NOT NULL,
    is_ttm BOOLEAN DEFAULT FALSE,
    is_half_year BOOLEAN DEFAULT FALSE,
    sort_order INT NOT NULL
);

-- 3. dim_sector
CREATE TABLE dim_sector (
    sector_id INT PRIMARY KEY,
    sector_name VARCHAR(100) NOT NULL UNIQUE,
    sector_code VARCHAR(100) NOT NULL UNIQUE,
    description TEXT
);

-- 4. dim_health_label
CREATE TABLE dim_health_label (
    label_id INT PRIMARY KEY,
    label_name VARCHAR(50) NOT NULL UNIQUE,
    min_score INT NOT NULL,
    max_score INT NOT NULL,
    color_hex VARCHAR(10) NOT NULL
);

-- -----------------------------------------------------
-- FACT TABLES
-- -----------------------------------------------------

-- 1. fact_profit_loss (1 row per company per year)
CREATE TABLE fact_profit_loss (
    symbol VARCHAR(20) REFERENCES dim_company(symbol) ON DELETE CASCADE,
    year_id INT REFERENCES dim_year(year_id),
    sales NUMERIC(18, 2),
    expenses NUMERIC(18, 2),
    operating_profit NUMERIC(18, 2),
    opm_pct NUMERIC(15, 4),
    other_income NUMERIC(18, 2),
    interest NUMERIC(18, 2),
    depreciation NUMERIC(18, 2),
    profit_before_tax NUMERIC(18, 2),
    tax_pct NUMERIC(15, 4),
    net_profit NUMERIC(18, 2),
    eps NUMERIC(15, 4),
    dividend_payout_pct NUMERIC(15, 4),
    net_profit_margin_pct NUMERIC(15, 4),
    expense_ratio_pct NUMERIC(15, 4),
    interest_coverage NUMERIC(15, 4),
    PRIMARY KEY (symbol, year_id)
);

-- 2. fact_balance_sheet (1 row per company per year)
CREATE TABLE fact_balance_sheet (
    symbol VARCHAR(20) REFERENCES dim_company(symbol) ON DELETE CASCADE,
    year_id INT REFERENCES dim_year(year_id),
    equity_capital NUMERIC(18, 2),
    reserves NUMERIC(18, 2),
    borrowings NUMERIC(18, 2),
    other_liabilities NUMERIC(18, 2),
    total_liabilities NUMERIC(18, 2),
    fixed_assets NUMERIC(18, 2),
    cwip NUMERIC(18, 2),
    investments NUMERIC(18, 2),
    other_assets NUMERIC(18, 2),
    total_assets NUMERIC(18, 2),
    debt_to_equity NUMERIC(15, 4),
    equity_ratio NUMERIC(15, 4),
    book_value_per_share NUMERIC(18, 4),
    asset_turnover NUMERIC(15, 4),
    return_on_assets NUMERIC(15, 4),
    PRIMARY KEY (symbol, year_id)
);

-- 3. fact_cash_flow (1 row per company per year)
CREATE TABLE fact_cash_flow (
    symbol VARCHAR(20) REFERENCES dim_company(symbol) ON DELETE CASCADE,
    year_id INT REFERENCES dim_year(year_id),
    operating_activity NUMERIC(18, 2),
    investing_activity NUMERIC(18, 2),
    financing_activity NUMERIC(18, 2),
    net_cash_flow NUMERIC(18, 2),
    free_cash_flow NUMERIC(18, 2),
    cash_conversion_ratio NUMERIC(15, 4),
    PRIMARY KEY (symbol, year_id)
);

-- 4. fact_analysis (1 row per company per period)
CREATE TABLE fact_analysis (
    symbol VARCHAR(20) REFERENCES dim_company(symbol) ON DELETE CASCADE,
    period_label VARCHAR(10), -- '10Y', '5Y', '3Y', 'TTM'
    compounded_sales_growth_pct NUMERIC(15, 4),
    compounded_profit_growth_pct NUMERIC(15, 4),
    stock_price_cagr_pct NUMERIC(15, 4),
    roe_pct NUMERIC(15, 4),
    PRIMARY KEY (symbol, period_label)
);

-- 5. fact_ml_scores (1 row per company per score run)
CREATE TABLE fact_ml_scores (
    symbol VARCHAR(20) REFERENCES dim_company(symbol) ON DELETE CASCADE,
    computed_at TIMESTAMP NOT NULL,
    overall_score NUMERIC(15, 2) NOT NULL,
    profitability_score NUMERIC(15, 2),
    growth_score NUMERIC(15, 2),
    leverage_score NUMERIC(15, 2),
    cashflow_score NUMERIC(15, 2),
    dividend_score NUMERIC(15, 2),
    trend_score NUMERIC(15, 2),
    health_label VARCHAR(50),
    PRIMARY KEY (symbol, computed_at)
);

-- 6. fact_pros_cons (1 row per insight per company)
CREATE TABLE fact_pros_cons (
    id SERIAL PRIMARY KEY,
    symbol VARCHAR(20) REFERENCES dim_company(symbol) ON DELETE CASCADE,
    is_pro BOOLEAN NOT NULL,
    category VARCHAR(100) NOT NULL,
    text TEXT NOT NULL,
    source VARCHAR(50) DEFAULT 'MANUAL',
    confidence NUMERIC(5, 2) DEFAULT 1.00,
    generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 7. fact_documents (BSE report links per company per year)
CREATE TABLE fact_documents (
    symbol VARCHAR(20) REFERENCES dim_company(symbol) ON DELETE CASCADE,
    fiscal_year INT NOT NULL,
    year_id INT REFERENCES dim_year(year_id),
    annual_report_url TEXT,
    PRIMARY KEY (symbol, fiscal_year)
);

-- -----------------------------------------------------
-- INDEXES FOR OPTIMAL JOIN PERFORMANCE
-- -----------------------------------------------------
CREATE INDEX idx_fpl_symbol ON fact_profit_loss(symbol);
CREATE INDEX idx_fpl_year ON fact_profit_loss(year_id);
CREATE INDEX idx_fbs_symbol ON fact_balance_sheet(symbol);
CREATE INDEX idx_fbs_year ON fact_balance_sheet(year_id);
CREATE INDEX idx_fcf_symbol ON fact_cash_flow(symbol);
CREATE INDEX idx_fcf_year ON fact_cash_flow(year_id);
CREATE INDEX idx_fa_symbol ON fact_analysis(symbol);
CREATE INDEX idx_fpc_symbol ON fact_pros_cons(symbol);
CREATE INDEX idx_fdoc_symbol ON fact_documents(symbol);
