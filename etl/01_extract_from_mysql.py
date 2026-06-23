import os
import re
import pandas as pd

RAW_DIR = os.path.join("data", "raw")
DRIVE_DIR = os.path.join(RAW_DIR, "drive-download-20260622T181745Z-3-001")

TABLES = [
    "companies",
    "analysis",
    "balancesheet",
    "profitandloss",
    "cashflow",
    "prosandcons",
    "documents"
]

def parse_sql_insert_values(values_str):
    """
    Parses values string from SQL INSERT statement, e.g. (1, 'val', NULL), (2, 'val2', 3.5)
    Handling escaped quotes, NULLs, and comma separators.
    """
    records = []
    current_record = []
    current_val = []
    in_quote = False
    quote_char = None
    escaped = False
    in_parens = False
    
    i = 0
    n = len(values_str)
    while i < n:
        c = values_str[i]
        if escaped:
            current_val.append(c)
            escaped = False
            i += 1
            continue
        
        if c == '\\':
            escaped = True
            i += 1
            continue
            
        if in_quote:
            if c == quote_char:
                # Check for double quote escape '' or "" in SQL
                if i + 1 < n and values_str[i+1] == quote_char:
                    current_val.append(quote_char)
                    i += 2
                    continue
                in_quote = False
                quote_char = None
            else:
                current_val.append(c)
        else:
            if c in ("'", '"', '`'):
                in_quote = True
                quote_char = c
            elif c == '(':
                if not in_parens:
                    in_parens = True
                    current_record = []
                    current_val = []
            elif c == ')':
                if in_parens:
                    val = "".join(current_val).strip()
                    current_record.append(val)
                    records.append(current_record)
                    in_parens = False
            elif c == ',':
                if in_parens:
                    val = "".join(current_val).strip()
                    current_record.append(val)
                    current_val = []
            else:
                if in_parens:
                    current_val.append(c)
        i += 1
    return records

def clean_sql_value(val):
    val = val.strip()
    if val.upper() in ("NULL", "NONE") or val == "":
        return None
    # Remove surrounding single quotes if present
    if val.startswith("'") and val.endswith("'"):
        val = val[1:-1]
    elif val.startswith('"') and val.endswith('"'):
        val = val[1:-1]
    return val

def extract_from_sql_dump(sql_path):
    print(f"Reading SQL file: {sql_path}")
    with open(sql_path, "r", encoding="utf-8", errors="ignore") as f:
        content = f.read()

    # Find table inserts
    # Regex pattern to find: INSERT INTO `table_name` VALUES ( ... );
    pattern = re.compile(r"INSERT\s+INTO\s+[`\"']?(\w+)[`\"']?\s+VALUES\s*(.*?\);)", re.IGNORECASE | re.DOTALL)
    
    extracted_data = {}
    for match in pattern.finditer(content):
        table_name = match.group(1).lower()
        if table_name in TABLES or table_name + "s" in TABLES: # handle plural variation if any
            normalized_name = table_name if table_name in TABLES else table_name + "s"
            values_str = match.group(2)
            
            # Remove trailing semicolon
            if values_str.endswith(";"):
                values_str = values_str[:-1]
                
            records = parse_sql_insert_values(values_str)
            cleaned_records = [[clean_sql_value(v) for v in rec] for rec in records]
            
            if normalized_name not in extracted_data:
                extracted_data[normalized_name] = []
            extracted_data[normalized_name].extend(cleaned_records)

    # Convert to DataFrames and save
    for table, records in extracted_data.items():
        if not records:
            continue
        df = pd.DataFrame(records)
        output_csv = os.path.join(RAW_DIR, f"{table}.csv")
        df.to_csv(output_csv, index=False)
        print(f"Extracted {table} from SQL: {len(df)} rows, columns: {list(df.columns)}")

    return len(extracted_data) > 0

def extract_from_excel_files():
    print("SQL dump not found or empty. Extracting from Excel files in drive-download folder...")
    extracted_any = False
    
    # We will map files to table names
    file_mapping = {
        "companies.xlsx": "companies",
        "analysis.xlsx": "analysis",
        "balancesheet.xlsx": "balancesheet",
        "profitandloss.xlsx": "profitandloss",
        "cashflow.xlsx": "cashflow",
        "prosandcons.xlsx": "prosandcons",
        "documents.xlsx": "documents"
    }
    
    for filename, table in file_mapping.items():
        filepath = os.path.join(DRIVE_DIR, filename)
        if os.path.exists(filepath):
            print(f"Reading Excel: {filepath}")
            df = pd.read_excel(filepath, skiprows=1)
            output_csv = os.path.join(RAW_DIR, f"{table}.csv")
            df.to_csv(output_csv, index=False)
            print(f"Saved {table}.csv: {len(df)} rows, columns: {list(df.columns)}")
            extracted_any = True
        else:
            print(f"Warning: File {filepath} not found.")
            
    return extracted_any

def main():
    os.makedirs(RAW_DIR, exist_ok=True)
    sql_dump_path = os.path.join(RAW_DIR, "scriptticker.sql")
    
    success = False
    if os.path.exists(sql_dump_path):
        try:
            success = extract_from_sql_dump(sql_dump_path)
        except Exception as e:
            print(f"Error parsing SQL dump: {e}. Falling back to Excel extraction.")
            success = False
            
    if not success:
        success = extract_from_excel_files()
        
    if success:
        print("Data extraction step completed successfully.")
    else:
        print("Data extraction failed. No source files found.")

if __name__ == "__main__":
    main()
