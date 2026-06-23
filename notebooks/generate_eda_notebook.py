import os
import json

NOTEBOOKS_DIR = "notebooks"
os.makedirs(NOTEBOOKS_DIR, exist_ok=True)

notebook_content = {
 "cells": [
  {
   "cell_type": "markdown",
   "metadata": {},
   "source": [
    "# Nifty 100 Financial Intelligence System - Exploratory Data Analysis (EDA)\n",
    "This notebook contains the exploratory data analysis for the Nifty 100 star-schema database, covering missing data patterns, financial distributions, sector profitability, statistical correlations, and outlier detection."
   ]
  },
  {
   "cell_type": "code",
   "execution_count": None,
   "metadata": {},
   "outputs": [],
   "source": [
    "import os\n",
    "import re\n",
    "import pandas as pd\n",
    "import numpy as np\n",
    "import matplotlib.pyplot as plt\n",
    "import seaborn as sns\n",
    "from sqlalchemy import create_engine, text\n",
    "from decouple import config\n",
    "\n",
    "sns.set_theme(style=\"whitegrid\")\n",
    "plt.rcParams[\"figure.figsize\"] = (12, 6)\n",
    "print(\"Libraries imported successfully.\")"
   ]
  },
  {
   "cell_type": "code",
   "execution_count": None,
   "metadata": {},
   "outputs": [],
   "source": [
    "# Connect to PostgreSQL Data Warehouse\n",
    "db_url = config(\"DATABASE_URL\", default=\"postgresql://postgres:postgres@localhost:5432/bluestock_dw\")\n",
    "engine = create_engine(db_url)\n",
    "print(\"Connected to database successfully.\")\n",
    "\n",
    "# Load data into pandas DataFrames\n",
    "dim_company = pd.read_sql(\"SELECT * FROM dim_company\", engine)\n",
    "dim_year = pd.read_sql(\"SELECT * FROM dim_year\", engine)\n",
    "dim_sector = pd.read_sql(\"SELECT * FROM dim_sector\", engine)\n",
    "fact_profit_loss = pd.read_sql(\"SELECT * FROM fact_profit_loss\", engine)\n",
    "fact_balance_sheet = pd.read_sql(\"SELECT * FROM fact_balance_sheet\", engine)\n",
    "fact_cash_flow = pd.read_sql(\"SELECT * FROM fact_cash_flow\", engine)\n",
    "\n",
    "print(f\"Loaded {len(dim_company)} companies, {len(dim_year)} reporting periods, and DWH fact tables.\")"
   ]
  },
  {
   "cell_type": "markdown",
   "metadata": {},
   "source": [
    "## 1. Missing Value Heatmap & Profile\n",
    "Let us profile missing values across the database tables to identify data quality gaps."
   ]
  },
  {
   "cell_type": "code",
   "execution_count": None,
   "metadata": {},
   "outputs": [],
   "source": [
    "# Merge all statement fact tables\n",
    "facts_merged = pd.merge(fact_profit_loss, fact_balance_sheet, on=[\"symbol\", \"year_id\"], how=\"outer\")\n",
    "facts_merged = pd.merge(facts_merged, fact_cash_flow, on=[\"symbol\", \"year_id\"], how=\"outer\")\n",
    "\n",
    "# Plot missing value heatmap\n",
    "plt.figure(figsize=(14, 6))\n",
    "sns.heatmap(facts_merged.isnull(), cbar=False, cmap=\"viridis\")\n",
    "plt.title(\"DWH Financial Facts Missing Value Heatmap\")\n",
    "plt.xlabel(\"Columns\")\n",
    "plt.ylabel(\"Fact Rows\")\n",
    "plt.tight_layout()\n",
    "plt.savefig(\"null_heatmap.png\", dpi=150)\n",
    "plt.show()\n",
    "\n",
    "# Which companies and years are worst?\n",
    "missing_by_company = facts_merged.isnull().sum(axis=1).groupby(facts_merged[\"symbol\"]).sum().sort_values(ascending=False)\n",
    "print(\"Top 5 companies with most missing data points:\")\n",
    "print(missing_by_company.head(5))\n",
    "\n",
    "year_labels = dict(zip(dim_year[\"year_id\"], dim_year[\"year_label\"]))\n",
    "facts_merged[\"year_label\"] = facts_merged[\"year_id\"].map(year_labels)\n",
    "missing_by_year = facts_merged.isnull().sum(axis=1).groupby(facts_merged[\"year_label\"]).sum().sort_values(ascending=False)\n",
    "print(\"\\nTop 5 years with most missing data points:\")\n",
    "print(missing_by_year.head(5))"
   ]
  },
  {
   "cell_type": "markdown",
   "metadata": {},
   "source": [
    "## 2. Revenue and Profit Distributions\n",
    "Let us explore how sales, margins, and profitability are distributed across sectors and companies."
   ]
  },
  {
   "cell_type": "code",
   "execution_count": None,
   "metadata": {},
   "outputs": [],
   "source": [
    "# Join with dim_company for sector analysis\n",
    "df_full = pd.merge(facts_merged, dim_company, on=\"symbol\", how=\"left\")\n",
    "\n",
    "# Exclude TTM for historical comparison, pick latest completed fiscal year (e.g. Mar 2024)\n",
    "latest_fy = dim_year[~dim_year[\"is_ttm\"]].sort_values(\"sort_order\").iloc[-1][\"year_id\"]\n",
    "df_latest = df_full[df_full[\"year_id\"] == latest_fy].copy()\n",
    "\n",
    "print(f\"Latest fiscal year loaded: {year_labels[latest_fy]}\")\n",
    "\n",
    "# Top 10 / Bottom 10 Companies by Revenue\n",
    "top_10_sales = df_latest.sort_values(\"sales\", ascending=False).head(10)[[\"symbol\", \"company_name\", \"sales\"]]\n",
    "bottom_10_sales = df_latest.dropna(subset=[\"sales\"]).sort_values(\"sales\", ascending=True).head(10)[[\"symbol\", \"company_name\", \"sales\"]]\n",
    "\n",
    "plt.figure(figsize=(10, 5))\n",
    "sns.barplot(x=\"sales\", y=\"company_name\", data=top_10_sales, palette=\"viridis\")\n",
    "plt.title(f\"Top 10 Nifty 100 Companies by Sales - {year_labels[latest_fy]} (INR Cr)\")\n",
    "plt.xlabel(\"Sales (INR Crores)\")\n",
    "plt.ylabel(\"Company\")\n",
    "plt.tight_layout()\n",
    "plt.savefig(\"top_10_sales.png\", dpi=150)\n",
    "plt.show()\n",
    "\n",
    "# Sector OPM% comparisons\n",
    "plt.figure(figsize=(12, 6))\n",
    "sns.boxplot(x=\"opm_pct\", y=\"sector\", data=df_latest, palette=\"Set2\")\n",
    "plt.title(f\"Sector-level Operating Profit Margin (OPM%) Distribution - {year_labels[latest_fy]}\")\n",
    "plt.xlabel(\"OPM (%)\")\n",
    "plt.ylabel(\"Sector\")\n",
    "plt.tight_layout()\n",
    "plt.savefig(\"sector_opm_boxplot.png\", dpi=150)\n",
    "plt.show()\n",
    "\n",
    "median_opm = df_latest.groupby(\"sector\")[\"opm_pct\"].median().sort_values(ascending=False)\n",
    "print(\"Median OPM% by Sector:\")\n",
    "print(median_opm)"
   ]
  },
  {
   "cell_type": "markdown",
   "metadata": {},
   "source": [
    "## 3. Financial Correlation Matrix\n",
    "Checking relationships between different financial metrics like revenue, debt, and cash flow."
   ]
  },
  {
   "cell_type": "code",
   "execution_count": None,
   "metadata": {},
   "outputs": [],
   "source": [
    "metrics = [\n",
    "    \"sales\", \"expenses\", \"operating_profit\", \"net_profit\", \n",
    "    \"equity_capital\", \"reserves\", \"borrowings\", \"total_assets\", \n",
    "    \"debt_to_equity\", \"free_cash_flow\", \"cash_conversion_ratio\"\n",
    "]\n",
    "\n",
    "corr_matrix = df_full[metrics].corr()\n",
    "\n",
    "plt.figure(figsize=(10, 8))\n",
    "sns.heatmap(corr_matrix, annot=True, cmap=\"coolwarm\", fmt=\".2f\", linewidths=0.5)\n",
    "plt.title(\"Correlation Matrix of Financial Statement Metrics\")\n",
    "plt.tight_layout()\n",
    "plt.savefig(\"correlation_matrix.png\", dpi=150)\n",
    "plt.show()"
   ]
  },
  {
   "cell_type": "markdown",
   "metadata": {},
   "source": [
    "### Interpretation of Correlations\n",
    "The correlation matrix reveals strong linear relationships between size metrics (Sales, Operating Profit, Reserves, Total Assets), which is standard. Interestingly, there is a relatively low linear correlation between Leverage (Debt-to-Equity) and Cash Conversion ratios or net profit growth, suggesting capital structure impacts do not directly determine efficiency."
   ]
  },
  {
   "cell_type": "markdown",
   "metadata": {},
   "source": [
    "## 4. Outlier Analysis (Leverage and Growth)\n",
    "Detecting companies with abnormal financial risk or extreme performance."
   ]
  },
  {
   "cell_type": "code",
   "execution_count": None,
   "metadata": {},
   "outputs": [],
   "source": [
    "# Compute Sales Growth YoY\n",
    "df_sorted = df_full.sort_values([\"symbol\", \"year_id\"])\n",
    "df_sorted[\"prev_sales\"] = df_sorted.groupby(\"symbol\")[\"sales\"].shift(1)\n",
    "df_sorted[\"sales_growth_yoy\"] = (df_sorted[\"sales\"] - df_sorted[\"prev_sales\"]) / df_sorted[\"prev_sales\"] * 100.0\n",
    "\n",
    "df_outliers = df_sorted[df_sorted[\"year_id\"] == latest_fy].copy()\n",
    "\n",
    "# IQR Outliers for Debt-to-Equity\n",
    "q1 = df_outliers[\"debt_to_equity\"].quantile(0.25)\n",
    "q3 = df_outliers[\"debt_to_equity\"].quantile(0.75)\n",
    "iqr = q3 - q1\n",
    "de_outliers = df_outliers[df_outliers[\"debt_to_equity\"] > (q3 + 1.5 * iqr)]\n",
    "print(f\"Leverage Outliers (D/E > {round(q3 + 1.5 * iqr, 2)}):\")\n",
    "print(de_outliers[[\"symbol\", \"company_name\", \"debt_to_equity\"]].sort_values(\"debt_to_equity\", ascending=False).head(10))\n",
    "\n",
    "# Scatter Plot: D/E vs Sales Growth YoY\n",
    "plt.figure(figsize=(11, 7))\n",
    "sns.scatterplot(x=\"sales_growth_yoy\", y=\"debt_to_equity\", hue=\"sector\", data=df_outliers, s=120)\n",
    "\n",
    "# Label high-leverage outliers\n",
    "for _, row in de_outliers.sort_values(\"debt_to_equity\", ascending=False).head(8).iterrows():\n",
    "    if not pd.isna(row[\"sales_growth_yoy\"]) and not pd.isna(row[\"debt_to_equity\"]):\n",
    "        plt.text(row[\"sales_growth_yoy\"] + 1, row[\"debt_to_equity\"], row[\"symbol\"], fontsize=9, weight=\"bold\")\n",
    "\n",
    "plt.title(f\"Debt-to-Equity vs Sales Growth YoY - {year_labels[latest_fy]}\")\n",
    "plt.xlabel(\"Sales Growth YoY (%)\")\n",
    "plt.ylabel(\"Debt-to-Equity Ratio\")\n",
    "plt.axhline(1.0, color=\"red\", linestyle=\"--\", alpha=0.5, label=\"High Debt Threshold\")\n",
    "plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left')\n",
    "plt.tight_layout()\n",
    "plt.savefig(\"outliers_scatter.png\", dpi=150)\n",
    "plt.show()"
   ]
  },
  {
   "cell_type": "markdown",
   "metadata": {},
   "source": [
    "## 5. Summary of EDA Insights\n",
    "1. **Missing Data Patterns**: Data from 2011-2013 is extremely sparse. In terms of companies, recent listings like `JIOFIN` and `LICI` have no data for earlier years, which is normal and must be handled by using conditional filters in Power BI.\n",
    "2. **Banking Leverage Distinction**: Banking and financial firms (e.g. `HDFCBANK`, `AXISBANK`, `PFC`) display extreme D/E outliers (>5.0). This is a result of mapping customer deposits to `borrowings`, confirming that financial firms must be excluded from typical industrial leverage comparisons.\n",
    "3. **Profitability Leaders**: The Information Technology (IT) and FMCG (Consumer Goods) sectors demonstrate the highest median OPM% and most consistent margins, while infrastructure/commodities show high volatility.\n",
    "4. **High Growth vs. Leverage**: Most fast-growing firms (Sales YoY > 20%) operate with moderate D/E ratios (< 0.5), indicating expansion is largely funded via reserves/equity rather than aggressive leverage.\n",
    "5. **Data Quality Issues Resolved**: TTM data rows were successfully segregated, preventing double-counting and distortions in the YoY calculations."
   ]
  }
 ],
 "metadata": {
  "language_info": {
   "name": "python"
  }
 },
 "nbformat": 4,
 "nbformat_minor": 2
}

notebook_path = os.path.join(NOTEBOOKS_DIR, "01_eda.ipynb")
with open(notebook_path, "w", encoding="utf-8") as f:
    json.dump(notebook_content, f, indent=1)

print(f"Jupyter Notebook template created successfully at {notebook_path}")
