import os
import re
import pandas as pd
import numpy as np

RAW_DIR = os.path.join("data", "raw")
CLEAN_DIR = os.path.join("data", "clean")
DRIVE_DIR = os.path.join(RAW_DIR, "drive-download-20260622T181745Z-3-001")
SUPPORTING_DIR = os.path.join(DRIVE_DIR, "supporting datasets")

def parse_year_string(year_str):
    if pd.isna(year_str) or not isinstance(year_str, (str, int, float)):
        return None, None, None, None, None, None
    
    year_str = str(year_str).strip()
    
    # Handle TTM
    if year_str.upper() == 'TTM':
        # TTM represents Trailing Twelve Months. Sort it at the very end
        return 'TTM', 9999, 'Q4', True, False, 999999
        
    # Match Month-Year formats, e.g. "Mar 2024", "Mar-24", "Dec 2012"
    # Handling variations like "Mar 2023 15" or "Mar 2016 9m"
    match = re.match(r'^([a-zA-Z]{3})[- ]?(\d{2,4})', year_str)
    if match:
        month = match.group(1).capitalize()
        year_val = int(match.group(2))
        if year_val < 100:
            year_val += 2000
            
        q_map = {'Jun': 'Q1', 'Sep': 'Q2', 'Dec': 'Q3', 'Mar': 'Q4'}
        quarter = q_map.get(month, 'Q4')
        is_half_year = month in ('Sep', 'Jun')
        
        m_map = {'Jan': 1, 'Feb': 2, 'Mar': 3, 'Apr': 4, 'May': 5, 'Jun': 6, 'Jul': 7, 'Aug': 8, 'Sep': 9, 'Oct': 10, 'Nov': 11, 'Dec': 12}
        sort_order = year_val * 100 + m_map.get(month, 12)
        
        return f"{month} {year_val}", year_val, quarter, False, is_half_year, sort_order

    # Match numeric year like "2013" or "2013.5" (float conversion residue)
    match_num = re.match(r'^(\d{4})', year_str)
    if match_num:
        year_val = int(match_num.group(1))
        # Default to March of that year
        return f"Mar {year_val}", year_val, 'Q4', False, False, year_val * 100 + 3
        
    return year_str, 2024, 'Q4', False, False, 202412

def parse_growth_string(val_str):
    if pd.isna(val_str) or not isinstance(val_str, (str, int, float)):
        return None, None
    val_str = str(val_str).strip()
    
    # Identify period
    period = None
    if "10 Year" in val_str:
        period = "10Y"
    elif "5 Year" in val_str:
        period = "5Y"
    elif "3 Year" in val_str:
        period = "3Y"
    elif "1 Year" in val_str or "Last Year" in val_str or "TTM" in val_str:
        period = "TTM"
        
    # Extract number (supports negatives and decimals)
    match = re.search(r'(-?\d+(?:\.\d+)?)\s*%', val_str)
    value = None
    if match:
        value = float(match.group(1))
    return period, value

def get_allowed_sector(symbol, broad, sub, name):
    symbol = str(symbol).upper().strip()
    broad = str(broad).lower() if not pd.isna(broad) else ''
    sub = str(sub).lower() if not pd.isna(sub) else ''
    name = str(name).lower()
    
    specials = {
        'ABB': 'Power', 'BEL': 'IT', 'BHEL': 'Power', 'HAL': 'Consumer Goods',
        'LT': 'Holding Company', 'SIEMENS': 'Power', 'DLF': 'Consumer Goods',
        'BHARTIARTL': 'Consumer Goods', 'HINDALCO': 'Consumer Goods',
        'JINDALSTEL': 'Consumer Goods', 'JSWSTEEL': 'Consumer Goods',
        'TATASTEEL': 'Consumer Goods', 'GRASIM': 'Cement', 'ADANIENT': 'Holding Company',
        'ADANIENSOL': 'Power', 'ADANIGREEN': 'Power', 'ADANIPORTS': 'Ports',
        'ADANIPOWER': 'Power', 'ATGL': 'Energy', 'AMBUJACEM': 'Cement',
        'APOLLOHOSP': 'Healthcare', 'ASIANPAINT': 'Paint', 'AXISBANK': 'Banking',
        'BAJAJ-AUTO': 'Auto', 'BAJFINANCE': 'NBFC', 'BAJAJFINSV': 'Holding Company',
        'BAJAJHLDNG': 'Holding Company', 'BANKBARODA': 'Banking', 'BERGEPAINT': 'Paint',
        'BPCL': 'Energy', 'BOSCHLTD': 'Auto', 'CIPLA': 'Healthcare', 'COALINDIA': 'Energy',
        'COLPAL': 'Consumer Goods', 'DRREDDY': 'Healthcare', 'EICHERMOT': 'Auto',
        'GAIL': 'Energy', 'HCLTECH': 'IT', 'HDFCBANK': 'Banking', 'HDFCLIFE': 'Insurance',
        'HEROMOTOCO': 'Auto', 'HINDUNILVR': 'Consumer Goods', 'ICICIBANK': 'Banking',
        'ICICIGI': 'Insurance', 'ICICIPRULI': 'Insurance', 'INDUSINDBK': 'Banking',
        'INFY': 'IT', 'IOC': 'Energy', 'ITC': 'Consumer Goods', 'KOTAKBANK': 'Banking',
        'LTIM': 'IT', 'M&M': 'Auto', 'MARUTI': 'Auto', 'NESTLEIND': 'Consumer Goods',
        'NTPC': 'Power', 'ONGC': 'Energy', 'POWERGRID': 'Power', 'PFC': 'NBFC',
        'PNB': 'Banking', 'RELIANCE': 'Energy', 'SBICARD': 'NBFC', 'SBILIFE': 'Insurance',
        'SBIN': 'Banking', 'SUNPHARMA': 'Healthcare', 'TATAELXSI': 'IT', 'TATAMOTORS': 'Auto',
        'TATAPOWER': 'Power', 'TCS': 'IT', 'TECHM': 'IT', 'TITAN': 'Consumer Goods',
        'ULTRACEMCO': 'Cement', 'VBL': 'Consumer Goods', 'WIPRO': 'IT'
    }
    
    if symbol in specials:
        return specials[symbol]
    
    if 'bank' in sub or 'banking' in sub or 'bank' in name: return 'Banking'
    if 'insurance' in sub or 'insurance' in name: return 'Insurance'
    if 'software' in sub or 'it services' in sub or 'information technology' in broad or 'computer' in sub: return 'IT'
    if 'pharmaceuticals' in sub or 'healthcare' in broad or 'biotechnology' in sub or 'pharma' in name or 'hospital' in name: return 'Healthcare'
    if 'cement' in sub or 'cement' in name: return 'Cement'
    if 'automobile' in sub or 'auto' in sub or 'automotive' in sub or 'vehicles' in sub or 'motor' in name: return 'Auto'
    if 'power' in sub or 'electricity' in sub or 'utilities' in broad or 'power' in name or 'green energy' in sub: return 'Power'
    if 'oil' in sub or 'gas' in sub or 'petroleum' in sub or 'refineries' in sub or 'coal' in sub: return 'Energy'
    if 'finance' in sub or 'financial services' in sub or 'investment' in sub or 'holding' in sub or 'diversified financial' in sub:
        if 'holding' in sub or 'holding' in name or 'investment' in sub: return 'Holding Company'
        return 'NBFC'
    if 'paint' in name or 'paints' in name: return 'Paint'
    if 'ports' in sub or 'port' in name: return 'Ports'
    if 'consumer goods' in broad or 'staples' in broad or 'beverages' in sub or 'food' in sub or 'personal products' in sub or 'household' in sub or 'retail' in sub or 'consumer durables' in sub:
        return 'Consumer Goods'
    
    if broad == 'financials': return 'NBFC'
    if broad == 'materials': return 'Cement' if 'cement' in name else 'Consumer Goods'
    if broad == 'utilities': return 'Power'
    return 'Consumer Goods'

def clean_value(x):
    if pd.isna(x):
        return None
    if isinstance(x, str):
        val = x.strip()
        if val.upper() in ("NULL", "NONE", ""):
            return None
        return val
    return x

def main():
    os.makedirs(CLEAN_DIR, exist_ok=True)
    
    # 1. Load raw files
    companies_df = pd.read_csv(os.path.join(RAW_DIR, "companies.csv"))
    analysis_df = pd.read_csv(os.path.join(RAW_DIR, "analysis.csv"))
    
    # Drop duplicates on key columns to enforce star schema constraints
    balancesheet_df = pd.read_csv(os.path.join(RAW_DIR, "balancesheet.csv")).drop_duplicates(subset=["company_id", "year"])
    profitloss_df = pd.read_csv(os.path.join(RAW_DIR, "profitandloss.csv")).drop_duplicates(subset=["company_id", "year"])
    cashflow_df = pd.read_csv(os.path.join(RAW_DIR, "cashflow.csv")).drop_duplicates(subset=["company_id", "year"])
    
    # Standardize AGTL ticker variation -> ATGL
    cashflow_df["company_id"] = cashflow_df["company_id"].replace("AGTL", "ATGL")
    
    prosandcons_df = pd.read_csv(os.path.join(RAW_DIR, "prosandcons.csv"))
    documents_df = pd.read_csv(os.path.join(RAW_DIR, "documents.csv")).drop_duplicates(subset=["company_id", "Year"])
    
    # Auto-generate entries for 8 companies that are present in facts but missing in companies.csv
    fact_symbols = set(balancesheet_df["company_id"].unique()) | set(profitloss_df["company_id"].unique()) | set(cashflow_df["company_id"].unique())
    missing_symbols = fact_symbols - set(companies_df["id"].unique())
    
    known_names = {
        "WIPRO": "Wipro Ltd.",
        "ULTRACEMCO": "UltraTech Cement Ltd.",
        "ZOMATO": "Zomato Ltd.",
        "VEDL": "Vedanta Ltd.",
        "VBL": "Varun Beverages Ltd.",
        "ZYDUSLIFE": "Zydus Lifesciences Ltd.",
        "UNIONBANK": "Union Bank of India Ltd.",
        "UNITDSPR": "United Spirits Ltd."
    }
    
    missing_rows = []
    for sym in sorted(list(missing_symbols)):
        cname = known_names.get(sym, f"{sym} India Ltd.")
        missing_rows.append({
            "id": sym,
            "company_logo": None,
            "company_name": cname,
            "chart_link": f"https://ticker.finology.in/company/{sym}",
            "about_company": f"{cname} is a publicly listed Indian corporation.",
            "website": None,
            "nse_profile": f"https://www.nseindia.com/get-quotes/equity?symbol={sym}",
            "bse_profile": None,
            "face_value": None,
            "book_value": None,
            "roce_percentage": None,
            "roe_percentage": None
        })
        
    if missing_rows:
        companies_df = pd.concat([companies_df, pd.DataFrame(missing_rows)], ignore_index=True)
        print(f"Added {len(missing_rows)} missing companies to master: {list(missing_symbols)}")
    
    # 2. Sector Classification & Mapping
    sectors_excel_path = os.path.join(SUPPORTING_DIR, "sectors.xlsx")
    if os.path.exists(sectors_excel_path):
        sec_df = pd.read_excel(sectors_excel_path)
    else:
        # Create empty template if sector.xlsx missing
        sec_df = pd.DataFrame(columns=["company_id", "broad_sector", "sub_sector"])
        
    merged_sectors = pd.merge(companies_df, sec_df, left_on="id", right_on="company_id", how="left")
    
    sector_mapping = []
    for idx, row in merged_sectors.iterrows():
        symbol = row["id_x"]
        broad = row.get("broad_sector", np.nan)
        sub = row.get("sub_sector", np.nan)
        cname = row["company_name"]
        sector = get_allowed_sector(symbol, broad, sub, cname)
        sub_sector = row.get("sub_sector", sector) if not pd.isna(row.get("sub_sector", np.nan)) else sector
        sector_mapping.append({
            "company_id": symbol,
            "sector": sector,
            "sub_sector": sub_sector
        })
        
    sector_mapping_df = pd.DataFrame(sector_mapping)
    sector_mapping_df.to_csv(os.path.join("data", "sector_mapping.csv"), index=False)
    print("Saved sector classification mapping to data/sector_mapping.csv")
    
    # 3. Build dim_sector
    unique_sectors = sector_mapping_df["sector"].unique()
    dim_sector_rows = []
    for i, s_name in enumerate(unique_sectors, 1):
        dim_sector_rows.append({
            "sector_id": i,
            "sector_name": s_name,
            "sector_code": s_name.upper().replace(" ", "_"),
            "description": f"{s_name} Sector Companies"
        })
    dim_sector_df = pd.DataFrame(dim_sector_rows)
    dim_sector_df.to_csv(os.path.join(CLEAN_DIR, "dim_sector.csv"), index=False)
    
    # 4. Build dim_company
    companies_clean = companies_df.copy()
    companies_clean["company_name"] = companies_clean["company_name"].apply(lambda x: str(x).strip().replace("\r\n", "").replace("\n", "") if not pd.isna(x) else x)
    companies_clean = pd.merge(companies_clean, sector_mapping_df, left_on="id", right_on="company_id", how="left")
    
    dim_company = pd.DataFrame({
        "symbol": companies_clean["id"],
        "company_name": companies_clean["company_name"],
        "sector": companies_clean["sector"],
        "sub_sector": companies_clean["sub_sector"],
        "company_logo": companies_clean["company_logo"],
        "website": companies_clean["website"],
        "nse_url": companies_clean["nse_profile"],
        "bse_url": companies_clean["bse_profile"],
        "face_value": companies_clean["face_value"],
        "book_value": companies_clean["book_value"],
        "about_company": companies_clean["about_company"]
    })
    dim_company.to_csv(os.path.join(CLEAN_DIR, "dim_company.csv"), index=False)
    
    # 5. Year parsing and standardization (across balancesheet, profitloss, cashflow)
    year_map = {}
    all_raw_years = set(balancesheet_df["year"].unique()) | set(profitloss_df["year"].unique()) | set(cashflow_df["year"].unique())
    
    for y in all_raw_years:
        y_label, fy, q, is_t, is_h, s_order = parse_year_string(y)
        if y_label is not None:
            year_map[y] = {
                "year_label": y_label,
                "fiscal_year": fy,
                "quarter": q,
                "is_ttm": is_t,
                "is_half_year": is_h,
                "sort_order": s_order
            }
            
    # Compile dim_year
    unique_year_records = []
    seen_labels = set()
    for _, info in year_map.items():
        label = info["year_label"]
        if label not in seen_labels:
            seen_labels.add(label)
            unique_year_records.append(info)
            
    dim_year_df = pd.DataFrame(unique_year_records).sort_values("sort_order").reset_index(drop=True)
    dim_year_df.insert(0, "year_id", range(1, len(dim_year_df) + 1))
    dim_year_df.to_csv(os.path.join(CLEAN_DIR, "dim_year.csv"), index=False)
    
    # Create helper dictionary to map raw year strings -> clean year_id
    year_to_id = {}
    for raw_y, info in year_map.items():
        label = info["year_label"]
        match_row = dim_year_df[dim_year_df["year_label"] == label]
        if not match_row.empty:
            year_to_id[raw_y] = match_row.iloc[0]["year_id"]

    # 6. Build dim_health_label
    dim_health_label_df = pd.DataFrame([
        {"label_id": 1, "label_name": "EXCELLENT", "min_score": 85, "max_score": 100, "color_hex": "#2ECC71"},
        {"label_id": 2, "label_name": "GOOD", "min_score": 70, "max_score": 84, "color_hex": "#2E75B6"},
        {"label_id": 3, "label_name": "AVERAGE", "min_score": 50, "max_score": 69, "color_hex": "#F39C12"},
        {"label_id": 4, "label_name": "WEAK", "min_score": 35, "max_score": 49, "color_hex": "#E74C3C"},
        {"label_id": 5, "label_name": "POOR", "min_score": 0, "max_score": 34, "color_hex": "#7F1D1D"}
    ])
    dim_health_label_df.to_csv(os.path.join(CLEAN_DIR, "dim_health_label.csv"), index=False)

    # 7. Compute stable shares outstanding for each company
    # shares_outstanding = net_profit / eps
    temp_pl = profitloss_df.copy()
    temp_pl["eps"] = pd.to_numeric(temp_pl["eps"], errors="coerce")
    temp_pl["net_profit"] = pd.to_numeric(temp_pl["net_profit"], errors="coerce")
    valid_shares = temp_pl[(temp_pl["eps"] > 0) & (temp_pl["net_profit"] > 0)].copy()
    valid_shares["shares"] = valid_shares["net_profit"] / valid_shares["eps"]
    shares_map = valid_shares.groupby("company_id")["shares"].median().to_dict()
    
    # Fallback for companies with no valid EPS or profit
    for c_id in companies_df["id"]:
        if c_id not in shares_map or pd.isna(shares_map[c_id]):
            # Use general default if not calculable, say 10 Crore shares
            shares_map[c_id] = 10.0

    # 8. Clean and build fact_profit_loss
    pl_clean = profitloss_df.copy()
    pl_clean["year_id"] = pl_clean["year"].map(year_to_id)
    pl_clean = pl_clean.dropna(subset=["year_id"]).drop_duplicates(subset=["company_id", "year_id"])
    # Convert numerical columns
    num_cols_pl = ["sales", "expenses", "operating_profit", "opm_percentage", "other_income", "interest", "depreciation", "profit_before_tax", "tax_percentage", "net_profit", "eps", "dividend_payout"]
    for col in num_cols_pl:
        pl_clean[col] = pd.to_numeric(pl_clean[col].apply(clean_value), errors="coerce")
        
    # Computed columns
    pl_clean["net_profit_margin_pct"] = np.where(pl_clean["sales"] > 0, (pl_clean["net_profit"] / pl_clean["sales"]) * 100.0, np.nan)
    pl_clean["expense_ratio_pct"] = np.where(pl_clean["sales"] > 0, (pl_clean["expenses"] / pl_clean["sales"]) * 100.0, np.nan)
    pl_clean["interest_coverage"] = np.where(pl_clean["interest"] > 0, pl_clean["operating_profit"] / pl_clean["interest"], np.nan)
    
    fact_profit_loss = pd.DataFrame({
        "symbol": pl_clean["company_id"],
        "year_id": pl_clean["year_id"],
        "sales": pl_clean["sales"],
        "expenses": pl_clean["expenses"],
        "operating_profit": pl_clean["operating_profit"],
        "opm_pct": pl_clean["opm_percentage"],
        "other_income": pl_clean["other_income"],
        "interest": pl_clean["interest"],
        "depreciation": pl_clean["depreciation"],
        "profit_before_tax": pl_clean["profit_before_tax"],
        "tax_pct": pl_clean["tax_percentage"],
        "net_profit": pl_clean["net_profit"],
        "eps": pl_clean["eps"],
        "dividend_payout_pct": pl_clean["dividend_payout"],
        "net_profit_margin_pct": pl_clean["net_profit_margin_pct"],
        "expense_ratio_pct": pl_clean["expense_ratio_pct"],
        "interest_coverage": pl_clean["interest_coverage"]
    }).dropna(subset=["year_id"])
    fact_profit_loss["year_id"] = fact_profit_loss["year_id"].astype(int)
    fact_profit_loss.to_csv(os.path.join(CLEAN_DIR, "fact_profit_loss.csv"), index=False)

    # 9. Clean and build fact_balance_sheet
    bs_clean = balancesheet_df.copy()
    bs_clean["year_id"] = bs_clean["year"].map(year_to_id)
    bs_clean = bs_clean.dropna(subset=["year_id"]).drop_duplicates(subset=["company_id", "year_id"])
    num_cols_bs = ["equity_capital", "reserves", "borrowings", "other_liabilities", "total_liabilities", "fixed_assets", "cwip", "investments", "other_asset", "total_assets"]
    for col in num_cols_bs:
        bs_clean[col] = pd.to_numeric(bs_clean[col].apply(clean_value), errors="coerce").fillna(0)
        
    # Computed columns
    eq_fund = bs_clean["equity_capital"] + bs_clean["reserves"]
    bs_clean["debt_to_equity"] = np.where(eq_fund != 0, bs_clean["borrowings"] / eq_fund, np.nan)
    bs_clean["equity_ratio"] = np.where(bs_clean["total_assets"] > 0, eq_fund / bs_clean["total_assets"], np.nan)
    
    # Book value per share
    sh_outstanding = bs_clean["company_id"].map(shares_map)
    bs_clean["book_value_per_share"] = np.where(sh_outstanding > 0, eq_fund / sh_outstanding, np.nan)
    
    # Join with Sales & Profit for asset turnover & ROA
    # We will do a merge with fact_profit_loss to compute asset_turnover and return_on_assets
    bs_merged = pd.merge(bs_clean, fact_profit_loss, left_on=["company_id", "year_id"], right_on=["symbol", "year_id"], how="left")
    bs_clean["asset_turnover"] = np.where(bs_clean["total_assets"].values > 0, bs_merged["sales"].values / bs_clean["total_assets"].values, np.nan)
    bs_clean["return_on_assets"] = np.where(bs_clean["total_assets"].values > 0, (bs_merged["net_profit"].values / bs_clean["total_assets"].values) * 100.0, np.nan)

    fact_balance_sheet = pd.DataFrame({
        "symbol": bs_clean["company_id"],
        "year_id": bs_clean["year_id"],
        "equity_capital": bs_clean["equity_capital"],
        "reserves": bs_clean["reserves"],
        "borrowings": bs_clean["borrowings"],
        "other_liabilities": bs_clean["other_liabilities"],
        "total_liabilities": bs_clean["total_liabilities"],
        "fixed_assets": bs_clean["fixed_assets"],
        "cwip": bs_clean["cwip"],
        "investments": bs_clean["investments"],
        "other_assets": bs_clean["other_asset"], # standardizing spelling to plural
        "total_assets": bs_clean["total_assets"],
        "debt_to_equity": bs_clean["debt_to_equity"],
        "equity_ratio": bs_clean["equity_ratio"],
        "book_value_per_share": bs_clean["book_value_per_share"],
        "asset_turnover": bs_clean["asset_turnover"],
        "return_on_assets": bs_clean["return_on_assets"]
    }).dropna(subset=["year_id"])
    fact_balance_sheet["year_id"] = fact_balance_sheet["year_id"].astype(int)
    fact_balance_sheet.to_csv(os.path.join(CLEAN_DIR, "fact_balance_sheet.csv"), index=False)

    # 10. Clean and build fact_cash_flow
    cf_clean = cashflow_df.copy()
    cf_clean["year_id"] = cf_clean["year"].map(year_to_id)
    cf_clean = cf_clean.dropna(subset=["year_id"]).drop_duplicates(subset=["company_id", "year_id"])
    num_cols_cf = ["operating_activity", "investing_activity", "financing_activity", "net_cash_flow"]
    for col in num_cols_cf:
        cf_clean[col] = pd.to_numeric(cf_clean[col].apply(clean_value), errors="coerce").fillna(0)
        
    cf_clean["free_cash_flow"] = cf_clean["operating_activity"] + cf_clean["investing_activity"]
    
    # Cash conversion ratio: operating_activity / net_profit
    cf_merged = pd.merge(cf_clean, fact_profit_loss, left_on=["company_id", "year_id"], right_on=["symbol", "year_id"], how="left")
    cf_clean["cash_conversion_ratio"] = np.where(cf_merged["net_profit"].values != 0, cf_clean["operating_activity"].values / cf_merged["net_profit"].values, np.nan)

    fact_cash_flow = pd.DataFrame({
        "symbol": cf_clean["company_id"],
        "year_id": cf_clean["year_id"],
        "operating_activity": cf_clean["operating_activity"],
        "investing_activity": cf_clean["investing_activity"],
        "financing_activity": cf_clean["financing_activity"],
        "net_cash_flow": cf_clean["net_cash_flow"],
        "free_cash_flow": cf_clean["free_cash_flow"],
        "cash_conversion_ratio": cf_clean["cash_conversion_ratio"]
    }).dropna(subset=["year_id"])
    fact_cash_flow["year_id"] = fact_cash_flow["year_id"].astype(int)
    fact_cash_flow.to_csv(os.path.join(CLEAN_DIR, "fact_cash_flow.csv"), index=False)

    # 11. Clean and build fact_analysis
    analysis_records = []
    for idx, row in analysis_df.iterrows():
        symbol = row["company_id"]
        
        # Parse compounding metrics for this row
        p_sales, v_sales = parse_growth_string(row["compounded_sales_growth"])
        p_prof, v_prof = parse_growth_string(row["compounded_profit_growth"])
        p_cagr, v_cagr = parse_growth_string(row["stock_price_cagr"])
        p_roe, v_roe = parse_growth_string(row["roe"])
        
        # Determine unique period label from cells (default to the most common one, e.g. p_sales)
        period = p_sales or p_prof or p_cagr or p_roe
        
        if period:
            analysis_records.append({
                "symbol": symbol,
                "period_label": period,
                "compounded_sales_growth_pct": v_sales,
                "compounded_profit_growth_pct": v_prof,
                "stock_price_cagr_pct": v_cagr,
                "roe_pct": v_roe
            })
            
    fact_analysis = pd.DataFrame(analysis_records)
    fact_analysis.to_csv(os.path.join(CLEAN_DIR, "fact_analysis.csv"), index=False)

    # 12. Clean and build fact_pros_cons
    pc_records = []
    for idx, row in prosandcons_df.iterrows():
        symbol = row["company_id"]
        pros_text = clean_value(row["pros"])
        cons_text = clean_value(row["cons"])
        
        if pros_text:
            pc_records.append({
                "symbol": symbol,
                "is_pro": True,
                "category": "General",
                "text": pros_text,
                "source": "MANUAL",
                "confidence": 1.0,
                "generated_at": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S")
            })
        if cons_text:
            pc_records.append({
                "symbol": symbol,
                "is_pro": False,
                "category": "General",
                "text": cons_text,
                "source": "MANUAL",
                "confidence": 1.0,
                "generated_at": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S")
            })
            
    fact_pros_cons = pd.DataFrame(pc_records)
    fact_pros_cons.to_csv(os.path.join(CLEAN_DIR, "fact_pros_cons.csv"), index=False)

    # 13. Clean and save documents.csv (normalized mapping)
    doc_clean = documents_df.copy()
    # BSE links sometimes have trailing spaces or backslashes
    doc_clean["Annual_Report"] = doc_clean["Annual_Report"].apply(clean_value)
    
    # Match BSE reports' years with year_ids
    # We can match them based on dim_year's fiscal_year
    doc_records = []
    for idx, row in doc_clean.iterrows():
        symbol = row["company_id"]
        fy = int(row["Year"])
        link = row["Annual_Report"]
        
        # Look up year_id for March ending of this fiscal year, or default to the closest year id
        # (e.g. if Year is 2024, map to 'Mar 2024')
        matching_year = dim_year_df[(dim_year_df["fiscal_year"] == fy) & (dim_year_df["quarter"] == 'Q4') & (~dim_year_df["is_ttm"])]
        if not matching_year.empty:
            y_id = matching_year.iloc[0]["year_id"]
        else:
            y_id = None
            
        doc_records.append({
            "symbol": symbol,
            "fiscal_year": fy,
            "year_id": y_id,
            "annual_report_url": link
        })
        
    clean_docs_df = pd.DataFrame(doc_records)
    clean_docs_df.to_csv(os.path.join(CLEAN_DIR, "clean_documents.csv"), index=False)

    print("Data cleaning and transformation completed successfully. Clean CSVs saved to data/clean/")

if __name__ == "__main__":
    main()
