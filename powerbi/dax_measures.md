# Power BI DAX Measures Library

This document contains the complete DAX measures library required for the Nifty 100 Financial Intelligence dashboards. Copy and paste these formulas into Power BI Desktop under a dedicated `_Measures` table.

---

## 1. Core Financial Aggregations

### Total Sales (INR Cr)
```dax
Total Sales = SUM(fact_profit_loss[sales])
```
* **Format**: Currency (INR), Decimal places: 2, Suffix: "Cr"

### Total Expenses (INR Cr)
```dax
Total Expenses = SUM(fact_profit_loss[expenses])
```
* **Format**: Currency (INR), Decimal places: 2, Suffix: "Cr"

### Total Operating Profit (INR Cr)
```dax
Total Operating Profit = SUM(fact_profit_loss[operating_profit])
```
* **Format**: Currency (INR), Decimal places: 2, Suffix: "Cr"

### Average Operating Profit Margin (%)
```dax
Average OPM% = AVERAGE(fact_profit_loss[opm_pct]) / 100
```
* **Format**: Percentage, Decimal places: 2

### Total Net Profit (INR Cr)
```dax
Total Net Profit = SUM(fact_profit_loss[net_profit])
```
* **Format**: Currency (INR), Decimal places: 2, Suffix: "Cr"

### Average EPS (INR)
```dax
Average EPS = AVERAGE(fact_profit_loss[eps])
```
* **Format**: Decimal number, Decimal places: 2

### Average Dividend Payout Ratio (%)
```dax
Average Dividend Payout% = AVERAGE(fact_profit_loss[dividend_payout_pct]) / 100
```
* **Format**: Percentage, Decimal places: 2

---

## 2. Balance Sheet & Cash Flow Ratios

### Total Borrowings (INR Cr)
```dax
Total Borrowings = SUM(fact_balance_sheet[borrowings])
```
* **Format**: Currency (INR), Decimal places: 2, Suffix: "Cr"

### Total Reserves (INR Cr)
```dax
Total Reserves = SUM(fact_balance_sheet[reserves])
```
* **Format**: Currency (INR), Decimal places: 2, Suffix: "Cr"

### Total Assets (INR Cr)
```dax
Total Assets = SUM(fact_balance_sheet[total_assets])
```
* **Format**: Currency (INR), Decimal places: 2, Suffix: "Cr"

### Average Debt-to-Equity (D/E) Ratio
```dax
Average D/E = AVERAGE(fact_balance_sheet[debt_to_equity])
```
* **Format**: Decimal number, Decimal places: 2

### Equity-to-Assets Ratio (Equity Ratio)
```dax
Average Equity Ratio = AVERAGE(fact_balance_sheet[equity_ratio])
```
* **Format**: Decimal number, Decimal places: 2

### Free Cash Flow (INR Cr)
```dax
Total Free Cash Flow = SUM(fact_cash_flow[free_cash_flow])
```
* **Format**: Currency (INR), Decimal places: 2, Suffix: "Cr"

### Average Cash Conversion Ratio (CCR)
```dax
Average CCR = AVERAGE(fact_cash_flow[cash_conversion_ratio])
```
* **Format**: Decimal number, Decimal places: 2

---

## 3. Growth & Time Intelligence

### Sales YoY Growth Rate (%)
```dax
Sales YoY Growth% = 
VAR CurrentSales = [Total Sales]
VAR CurrentSortOrder = SELECTEDVALUE(dim_year[sort_order])
VAR PrevSortOrder = CurrentSortOrder - 100 -- Standard fiscal calendar shift (e.g. Mar 2024 to Mar 2023)
VAR PrevSales = CALCULATE(
    [Total Sales],
    FILTER(ALL(dim_year), dim_year[sort_order] = PrevSortOrder)
)
RETURN 
    IF(
        NOT ISBLANK(PrevSales) && PrevSales <> 0,
        (CurrentSales - PrevSales) / PrevSales,
        BLANK()
    )
```
* **Format**: Percentage, Decimal places: 2

### Net Profit YoY Growth Rate (%)
```dax
Profit YoY Growth% = 
VAR CurrentProfit = [Total Net Profit]
VAR CurrentSortOrder = SELECTEDVALUE(dim_year[sort_order])
VAR PrevSortOrder = CurrentSortOrder - 100
VAR PrevProfit = CALCULATE(
    [Total Net Profit],
    FILTER(ALL(dim_year), dim_year[sort_order] = PrevSortOrder)
)
RETURN 
    IF(
        NOT ISBLANK(PrevProfit) && PrevProfit <> 0,
        (CurrentProfit - PrevProfit) / PrevProfit,
        BLANK()
    )
```
* **Format**: Percentage, Decimal places: 2

### 3-Year Sales CAGR (%)
```dax
3Y Sales CAGR = 
VAR CurrentSales = [Total Sales]
VAR CurrentSortOrder = SELECTEDVALUE(dim_year[sort_order])
VAR Sales3YAgo = CALCULATE(
    [Total Sales],
    FILTER(ALL(dim_year), dim_year[sort_order] = CurrentSortOrder - 300)
)
RETURN 
    IF(
        Sales3YAgo > 0 && CurrentSales > 0,
        (CurrentSales / Sales3YAgo) ^ (1/3) - 1,
        BLANK()
    )
```
* **Format**: Percentage, Decimal places: 2

---

## 4. Sector & Benchmark Context

### Sector Average OPM (%)
```dax
Sector Avg OPM% = 
CALCULATE(
    [Average OPM%], 
    ALL(dim_company[company_name], dim_company[symbol])
)
```
* **Format**: Percentage, Decimal places: 2

### Sector Average D/E Ratio
```dax
Sector Avg D/E = 
CALCULATE(
    [Average D/E],
    ALL(dim_company[company_name], dim_company[symbol])
)
```
* **Format**: Decimal number, Decimal places: 2

---

## 5. Risk & Industry Safety Flags

### Is Financial Company (Banking/NBFC/Insurance) Flag
```dax
Is Financial Company = 
IF(
    SELECTEDVALUE(dim_company[sector]) IN {"Banking", "NBFC", "Insurance"},
    1,
    0
)
```
* **Format**: Whole number (0 or 1). Use this flag to conditionally alter warnings or labels for banking leverage.

---

## 6. ML Scores & Health Card Metrics

### Average Health Score
```dax
Average Health Score = AVERAGE(fact_ml_scores[overall_score])
```
* **Format**: Decimal number, Decimal places: 1

### Excellent Health Company Count
```dax
Excellent Health Count = 
CALCULATE(
    COUNT(dim_company[symbol]),
    FILTER(fact_ml_scores, fact_ml_scores[overall_score] >= 85)
)
```
* **Format**: Whole number

### Weak or Poor Health Company Count
```dax
Weak/Poor Health Count = 
CALCULATE(
    COUNT(dim_company[symbol]),
    FILTER(fact_ml_scores, fact_ml_scores[overall_score] < 50)
)
```
* **Format**: Whole number

### Consistent Grower Flag (5+ Years of YoY Revenue Growth)
```dax
Consistent Grower Flag = 
VAR CompanySymbol = SELECTEDVALUE(dim_company[symbol])
VAR YearsWithGrowth = 
    COUNTROWS(
        FILTER(
            ADDCOLUMNS(
                CALCULATETABLE(
                    dim_year,
                    dim_year[is_ttm] = FALSE
                ),
                "GrowthVal", [Sales YoY Growth%]
            ),
            [GrowthVal] > 0
        )
    )
RETURN 
    IF(YearsWithGrowth >= 5, 1, 0)
```
* **Format**: Whole number (0 or 1)
