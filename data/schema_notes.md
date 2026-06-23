# Nifty 100 Dataset Schema Notes

This document describes the schema mapping, sample values, and data quality issues discovered during the initial extraction and profiling of the Nifty 100 raw datasets.

---

## 1. companies
* **Source Path**: `data/raw/companies.csv` (extracted from `companies.xlsx`)
* **Primary Key**: `id` (string, represents the stock ticker symbol e.g., "ABB", "TCS")
* **Grain**: 1 row per company (92 companies total)

### Columns & Types
| Column | Raw Type | Example Value | Description |
| :--- | :--- | :--- | :--- |
| `id` | object (str) | `'ABB'` | Company ticker/symbol |
| `company_logo` | object (str) | `'https://ticker-logos.s3.ap-south-1.amazonaws.com/ABB.png'` | URL of company logo |
| `company_name` | object (str) | `'ABB India Ltd.'` | Full company name |
| `chart_link` | object (str) | `'https://ticker.finology.in/company/ABB'` | URL of the detailed chart/info page |
| `about_company` | object (str) | `'ABB India Limited is an India-based technology company...'` | Short company bio |
| `website` | object (str) | `'http://www.abb.co.in'` | Official company homepage |
| `nse_profile` | object (str) | `'https://www.nseindia.com/get-quotes/equity?symbol=ABB'` | NSE profile link |
| `bse_profile` | object (str) | `'https://www.bseindia.com/stock-share-price/abb-india-ltd/abb/500002/'` | BSE profile link |
| `face_value` | float64 | `2.0` | Face value of share in INR |
| `book_value` | float64 | `288.75` | Book value per share in INR |
| `roce_percentage` | float64 | `32.22` | Return on Capital Employed (%) |
| `roe_percentage` | float64 | `34.9` | Return on Equity (%) |

### Key Issues & Findings
* **Row Count**: The dataset contains 92 records instead of 100, which means 8 Nifty 100 companies are missing from this raw slice.
* **Missing Values**: `roe_percentage` has 2 nulls; `company_logo`, `website`, `nse_profile`, `bse_profile`, `face_value`, `book_value`, and `roce_percentage` have 1 null each.
* **Whitespace**: `company_name` contains trailing spaces and newline characters (`\r\n`) that must be trimmed.
* **Encoding**: Banners at the top of the sheets needed to be skipped (`skiprows=1`) to avoid importing corrupt strings as column headers.

---

## 2. analysis
* **Source Path**: `data/raw/analysis.csv` (extracted from `analysis.xlsx`)
* **Grain**: 1 row per company per growth timeframe (20 rows total)

### Columns & Types
| Column | Raw Type | Example Value | Description |
| :--- | :--- | :--- | :--- |
| `id` | int64 | `1` | Database row identifier |
| `company_id` | object (str) | `'HDFCBANK'` | Company ticker (FK to `companies.id`) |
| `compounded_sales_growth` | object (str) | `'10 Years: 21%'` | Growth rate string |
| `compounded_profit_growth` | object (str) | `'10 Years: 22%'` | Growth rate string |
| `stock_price_cagr` | object (str) | `'10 Years: 15%'` | Stock CAGR rate string |
| `roe` | object (str) | `'10 Years: 17%'` | ROE rate string |

### Key Issues & Findings
* **Dataset Size**: Contains only 20 rows covering 5 companies: `HDFCBANK`, `SBILIFE`, `TCS`, `WIPRO`, `INFY`.
* **Data Format**: Numeric values are wrapped in text strings like `'10 Years: 21%'` or `'Last Year: 12%'`.
* **ETL Target**: Must split the string into a standardized period label (`10Y`, `5Y`, `3Y`, `TTM`) and a float value (`21.0`).

---

## 3. balancesheet
* **Source Path**: `data/raw/balancesheet.csv` (extracted from `balancesheet.xlsx`)
* **Grain**: 1 row per company per year (1312 rows total)

### Columns & Types
| Column | Raw Type | Example Value | Description |
| :--- | :--- | :--- | :--- |
| `id` | int64 | `136` | Database row identifier |
| `company_id` | object (str) | `'ABB'` | Company ticker (FK to `companies.id`) |
| `year` | object (str) | `'Dec 2012'` | Reporting period identifier |
| `equity_capital` | float64 | `42.41` | Share Capital (INR Cr) |
| `reserves` | int64 | `2040` | Reserves & Surplus (INR Cr) |
| `borrowings` | int64 | `0` | Total Borrowings (INR Cr) |
| `other_liabilities` | int64 | `2100` | Other liabilities (INR Cr) |
| `total_liabilities` | int64 | `4182` | Total liabilities (INR Cr) |
| `fixed_assets` | int64 | `1120` | Net Block/Fixed Assets (INR Cr) |
| `cwip` | int64 | `80` | Capital Work-In-Progress (INR Cr) |
| `investments` | int64 | `0` | Investments (INR Cr) |
| `other_asset` | int64 | `2982` | Other assets (INR Cr) |
| `total_assets` | int64 | `4182` | Total assets (INR Cr) |

### Key Issues & Findings
* **Year Formats**: Values are highly inconsistent: `'Dec 2012'`, `'Mar-24'`, `'2013'`, `'2024.5'`. Needs normalization to `'MMM YYYY'` format (e.g. `'Mar 2024'`).
* **Column Spelling**: The column `other_asset` is singular, but the star schema target is plural `other_assets`.
* **Financial Details**: For banking companies (e.g. `HDFCBANK`, `AXISBANK`), the `borrowings` field includes customer deposits. This is a critical business rule to note on dashboards because their Debt-to-Equity ratio will appear extremely high compared to non-financial companies.

---

## 4. profitandloss
* **Source Path**: `data/raw/profitandloss.csv` (extracted from `profitandloss.xlsx`)
* **Grain**: 1 row per company per year (1276 rows total)

### Columns & Types
| Column | Raw Type | Example Value | Description |
| :--- | :--- | :--- | :--- |
| `id` | int64 | `61` | Database row identifier |
| `company_id` | object (str) | `'ABB'` | Company ticker (FK to `companies.id`) |
| `year` | object (str) | `'Dec 2012'` | Reporting period identifier |
| `sales` | int64 | `7480` | Revenue/Sales (INR Cr) |
| `expenses` | int64 | `6900` | Operating expenses (INR Cr) |
| `operating_profit` | float64 | `580` | Operating profit (INR Cr) |
| `opm_percentage` | float64 | `7.75` | Operating profit margin (%) |
| `other_income` | int64 | `90` | Other non-operating income (INR Cr) |
| `interest` | int64 | `10` | Finance costs (INR Cr) |
| `depreciation` | int64 | `120` | Depreciation & Amortization (INR Cr) |
| `profit_before_tax` | int64 | `540` | Profit before tax (INR Cr) |
| `tax_percentage` | float64 | `30.0` | Effective tax rate (%) |
| `net_profit` | int64 | `145` | Net profit (INR Cr) |
| `eps` | float64 | `68.0` | Earnings per share (INR) |
| `dividend_payout` | float64 | `25.0` | Dividend payout ratio (%) |

### Key Issues & Findings
* **TTM Data**: Contains `'TTM'` entries in the `year` column. As per business rules, TTM must be flagged and excluded from historical CAGR calculations.
* **Period Lengths**: Year values like `'Mar 2023 15'` and `'Mar 2016 9m'` represent 15-month and 9-month reporting periods, respectively.
* **Nulls**: `operating_profit` (15 nulls), `opm_percentage` (15 nulls), `tax_percentage` (95 nulls), `eps` (5 nulls), `dividend_payout` (103 nulls) contain null values, particularly for earlier fiscal years.

---

## 5. cashflow
* **Source Path**: `data/raw/cashflow.csv` (extracted from `cashflow.xlsx`)
* **Grain**: 1 row per company per year (1187 rows total)

### Columns & Types
| Column | Raw Type | Example Value | Description |
| :--- | :--- | :--- | :--- |
| `id` | int64 | `37` | Database row identifier |
| `company_id` | object (str) | `'TCS'` | Company ticker (FK to `companies.id`) |
| `year` | object (str) | `'Mar-13'` | Reporting period identifier |
| `operating_activity` | float64 | `11245.0` | Cash from operating activities (INR Cr) |
| `investing_activity` | float64 | `-6038.0` | Cash from investing activities (INR Cr) |
| `financing_activity` | float64 | `-5729.0` | Cash from financing activities (INR Cr) |
| `net_cash_flow` | float64 | `-152.0` | Net change in cash (INR Cr) |

### Key Issues & Findings
* **Year Formats**: Uses `'Mar-13'`, `'Mar 2014'`, etc. Inconsistent with other tables.
* **Missing Data**: Has 2 null values for activities and net cash flow columns.
* **Computed Values**: `free_cash_flow` must be computed as `operating_activity + investing_activity`.

---

## 6. prosandcons
* **Source Path**: `data/raw/prosandcons.csv` (extracted from `prosandcons.xlsx`)
* **Grain**: 1 row per company (16 rows total)

### Columns & Types
| Column | Raw Type | Example Value | Description |
| :--- | :--- | :--- | :--- |
| `id` | int64 | `1` | Database row identifier |
| `company_id` | object (str) | `'ABB'` | Company ticker (FK to `companies.id`) |
| `pros` | object (str) | `'Company is expected to give good quarter'` | Pre-curated pros bullets |
| `cons` | object (str) | `'Stock is trading at 2.76 times its book value'` | Pre-curated cons bullets |

### Key Issues & Findings
* **Sparse Table**: Only has 16 records. Many companies have no entries. `pros` column contains 5 nulls.
* **ETL Target**: We must load these as rows in `fact_pros_cons` with flags: `is_pro = True` for pros, `is_pro = False` for cons.

---

## 7. documents
* **Source Path**: `data/raw/documents.csv` (extracted from `documents.xlsx`)
* **Grain**: 1 row per company per year (1585 rows total)

### Columns & Types
| Column | Raw Type | Example Value | Description |
| :--- | :--- | :--- | :--- |
| `id` | int64 | `1` | Database row identifier |
| `company_id` | object (str) | `'ABB'` | Company ticker (FK to `companies.id`) |
| `Year` | int64 | `2024` | Fiscal year (as integer) |
| `Annual_Report` | object (str) | `'https://www.bseindia.com/...'` | BSE annual report PDF link |

### Key Issues & Findings
* **Capitalization**: Column names are capitalized (`Year`, `Annual_Report`).
* **Year Representation**: Stored as an integer year (`2024`), unlike string formats in financial tables.
* **Missing Links**: 52 null values in `Annual_Report`.
