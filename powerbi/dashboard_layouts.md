# Power BI Dashboard Layouts and Visual Specifications

This document outlines the visual structure, layout configuration, and design standards for the 7 Power BI dashboards.

---

## 1. Visual Formatting Standards
To ensure a unified, professional look across all 7 dashboards, apply these styles consistently:
* **Primary Color**: `#1F4E79` (Dark Blue) — Used for headers, core KPI values, and primary series in bar charts.
* **Secondary Color**: `#2E75B6` (Medium Blue) — Used for secondary series, subtitles, and highlights.
* **Good / Positive Alert**: `#2ECC71` (Green) — Used for positive cash flow, growth, and excellent health ratings.
* **Warning / Neutral**: `#F39C12` (Orange) — Used for average health labels, moderate D/E (1-2), and warnings.
* **Bad / Negative Alert**: `#E74C3C` (Red) — Used for borrowings fill, net profit declines, and weak/poor health ratings.
* **Page Background**: `#F8F9FA` (Off-white)
* **Card/Visual Containers**: `#FFFFFF` (White) with 1px light grey border and subtle 2px drop shadow.
* **Font Family**: `Segoe UI`
  * Dashboard Title: `18pt` Bold, primary color, top-left aligned.
  * Card Values: `20pt` Bold.
  * Axis/Data Labels: `9pt` Regular, dark grey.
* **Footers**: "Data as of: April 2026. For educational purposes only. Not financial advice. Bluestock Fintech — Nifty 100 Financial Intelligence Platform."
* **Numbers**: Label INR values with "Cr" (Crores) suffix and display currency symbol.

---

## 2. Dashboard Configurations

### Dashboard 1 — Executive Market Overview
* **File**: `powerbi/01_executive_overview.pbix`
* **Audience**: Fund managers, CXOs
* **Page Count**: 3 pages
* **Page 1.1 — Market Snapshot**
  * Grid: 3 KPI Cards across the top. Sector Donut on mid-left, Health Bar on mid-right. Top 10 ROE on bottom-left, Bottom 10 Sales CAGR on bottom-right.
  * Slicers: Fiscal Year slider, Sector multiselect.
  * Visuals:
    * Card: Total Companies (`Count of dim_company[symbol]`)
    * Card: Avg ROE (`[ROE Last Year]`)
    * Card: Excellent Health Count (`[Excellent Health Count]`)
    * Card: Weak/Poor Health Count (`[Weak/Poor Health Count]`)
    * Donut: Company Count by Sector (`dim_sector[sector_name]`)
    * Matrix: Sector Average OPM% heat map (Rows: Sector, Columns: Fiscal Year, Values: `[Average OPM%]`).
* **Page 1.2 — Sector Performance**
  * Visuals:
    * Clustered Bar: Total Sales by Sector by Year.
    * Scatter Chart: X = Average Sales Growth 3Y, Y = Average ROE 3Y. Bubble Size = Total Revenue. Hue = Sector.
    * Treemap: Area = Total Revenue, Color = Average Health Score.
* **Page 1.3 — YoY Growth Tracker**
  * Visuals:
    * Line Chart: Total Nifty 100 Sales (sum) over Year.
    * Area Chart: Total Net Profit (sum) over Year.
    * Histogram: Distribution of 3Y Sales CAGR across all companies.

---

### Dashboard 2 — Company Deep Dive
* **File**: `powerbi/02_company_deep_dive.pbix`
* **Audience**: Research Analysts, Retail Investors
* **Page Count**: 4 pages (Driven by a single-select **Company Selector Dropdown** synced across all pages)
* **Page 2.1 — Financial Summary**
  * Visuals:
    * Card: Company Name (`dim_company[company_name]`)
    * Gauge: Health Score (`fact_ml_scores[overall_score]`). Zones: 0-35 Red, 35-50 Orange, 50-70 Yellow, 70-85 Light Green, 85-100 Green.
    * Combo Chart: Sales (Bars) vs Net Profit (Line) over 12 Years.
    * Line Chart: OPM% over years with a reference line for Sector Average.
    * Table: Years, Sales, Net Profit, OPM%, EPS, Dividend Payout.
* **Page 2.2 — Balance Sheet Health**
  * Visuals:
    * Line Chart: D/E Ratio over years with a reference line at 1.0 (Warning).
    * Stacked Bar: Asset Composition (Fixed Assets, Investments, Other Assets as % of Total Assets).
    * Shaded Area Chart: Borrowings (Red) vs Reserves (Green) stacked over years.
* **Page 2.3 — Cash Flow Analysis**
  * Visuals:
    * Waterfall: Cash Flow Waterfall (Operating, Investing, Financing, Net Cash Flow per year).
    * Line Chart: Free Cash Flow (Green for positive, Red for negative).
    * Dual-Line: Operating Cash Flow vs Net Profit to verify earnings quality.
* **Page 2.4 — Growth & Returns Analysis**
  * Visuals:
    * Radar Chart: Sales Growth, Profit Growth, Stock CAGR, ROE plotted for 10Y/5Y/3Y (using `fact_analysis`).
    * Combo Chart: Company ROE (Line) vs Shaded Area representing Sector Average range.
    * Table: ROE, ROCE, ROA measures for the last 5 years.

---

### Dashboard 3 — Sector Comparison Analyzer
* **File**: `powerbi/03_sector_comparison.pbix`
* **Audience**: Portfolio Managers
* **Page Count**: 3 pages
* **Page 3.1 — Sector vs Sector** (Slicer: Multi-select 2-4 sectors)
  * Visuals:
    * Clustered Bar: Total Sales per sector (last 5 years).
    * Line: Average OPM% comparison.
    * Line: Average D/E comparison.
    * Scorecard Matrix: Sector Name, Avg Health Score, Avg ROE, Best Company, Worst Company.
* **Page 3.2 — Companies Within a Sector** (Slicer: Single-select Sector)
  * Visuals:
    * Table: Company Name, Health Score, OPM%, D/E, 3Y Growth.
    * Horizontal Bar: Ranked by Total Revenue.
    * Grouped Bar: OPM% over last 3 years side by side for all companies in the sector.
* **Page 3.3 — Sector Trends Over Time**
  * Visuals:
    * Line Chart: Revenue growth per sector over a time range.
    * Stacked Bar: Count of companies per health label per sector.

---

### Dashboard 4 — Financial Health Scorecard
* **File**: `powerbi/04_health_scorecard.pbix`
* **Audience**: Risk Analysts
* **Page Count**: 2 pages
* **Page 4.1 — Health Score Leaderboard**
  * Visuals:
    * Table: Rank, Company, Sector, Health Score, Label, OPM%, D/E, 3Y Growth, ROE.
    * Box Plot: Health score distribution within each sector.
    * Table (Attention needed): Filtered to show only WEAK and POOR companies along with their key Cons text.
* **Page 4.2 — Scorecard Breakdown** (Slicer: Single-select Company)
  * Visuals:
    * Radar Chart: 6 scoring dimensions (Profitability, Growth, Leverage, Cash Flow, Dividend, Trend).
    * Bullet Lists: Table showing Pros (Green checkmarks) and Cons (Red crosses) from `fact_pros_cons`.
    * Bar Chart: Selected company's score vs Top 3 and Bottom 3 peers in the same sector.

---

### Dashboard 5 — Growth & Valuation Analytics
* **File**: `powerbi/05_growth_analytics.pbix`
* **Audience**: Growth Investors
* **Page Count**: 3 pages
* **Page 5.1 — Revenue & Profit Growth**
  * Visuals:
    * Scatter Chart: X = 5Y Sales CAGR, Y = 5Y Profit CAGR. Size = Revenue. Quadrants split at 10% and 10%.
    * Table: Consistent Growers (grew Sales every year for 5+ years).
    * Grouped Bar: 10Y vs 5Y vs 3Y vs TTM Sales CAGR.
* **Page 5.2 — Margin Evolution**
  * Visuals:
    * Matrix (Heat Map): Company vs Year. Values = OPM%. Colors: Red (<10%), Yellow (10-20%), Green (>20%).
    * Line Chart: Interest Coverage ratio (Reference lines at 2.0 and 3.0).
* **Page 5.3 — EPS & Earnings Quality**
  * Visuals:
    * Scatter: EPS 3Y Growth (X) vs Average Cash Conversion Ratio (Y).
    * Matrix: Net Profit over years. Red for loss, green for profit.

---

### Dashboard 6 — Debt & Leverage Monitor
* **File**: `powerbi/06_debt_leverage.pbix`
* **Audience**: Credit Risk Managers
* **Page Count**: 2 pages
* **Page 6.1 — Leverage Snapshot**
  * Visuals:
    * Heatmap Matrix: Company vs Year. Values = D/E. Color: Red (>2), Yellow (1-2), Green (<1).
    * Scatter: D/E (X) vs Interest Coverage (Y). Red quadrant on bottom-right = Danger zone.
    * Table: Debt-Free Companies (D/E < 0.1).
* **Page 6.2 — Debt Trajectory** (Slicer: Single-select Company)
  * Visuals:
    * Line Chart: Borrowings trend vs Sector Average reference line.
    * Dual-Line: Reserves vs Borrowings over years.
    * Bar Chart: Financing Activity (negative = paying debt, positive = issuing debt).

---

### Dashboard 7 — Dividend & Shareholder Returns
* **File**: `powerbi/07_dividend_returns.pbix`
* **Audience**: Income/Dividend Investors
* **Page Count**: 2 pages
* **Page 7.1 — Dividend Analysis**
  * Visuals:
    * Horizontal Bar: Top 20 Companies by 5Y average dividend payout.
    * Scatter: Dividend Payout % vs EPS CAGR 3Y.
    * Table: Consistent Dividend Payers (paid dividends every year for 5+ years).
* **Page 7.2 — Shareholder Value**
  * Visuals:
    * Line Chart: EPS over 10 years (Compounding progress).
    * Grouped Bar: ROE last year vs 3Y average vs 10Y average.
    * Radar Chart: ROE, dividend consistency, EPS growth, stock CAGR (Shareholder value picture).
