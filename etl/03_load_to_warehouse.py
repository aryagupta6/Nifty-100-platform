import os
import sys
import pandas as pd
from sqlalchemy import create_engine, text
from decouple import config

CLEAN_DIR = os.path.join("data", "clean")
SCHEMA_SQL_PATH = os.path.join("etl", "schema.sql")

def run_schema_initialization(engine):
    """
    Reads schema.sql and initializes the DWH tables.
    """
    if os.path.exists(SCHEMA_SQL_PATH):
        print(f"Reading and executing schema file: {SCHEMA_SQL_PATH}")
        with open(SCHEMA_SQL_PATH, "r", encoding="utf-8") as f:
            schema_sql = f.read()
            
        with engine.begin() as conn:
            # PostgreSQL can execute multi-statement SQL text in one go
            conn.execute(text(schema_sql))
        print("Star schema tables initialized successfully.")
    else:
        print(f"Warning: Schema file not found at {SCHEMA_SQL_PATH}. Skipping initialization.")

def clean_db_value(x):
    if pd.isna(x):
        return None
    # If float and represents a whole number, cast to int
    if isinstance(x, float):
        if x.is_integer():
            return int(x)
    return x

def upsert_dataframe(df, table_name, engine, keys):
    """
    Upserts a pandas DataFrame into a PostgreSQL table.
    - keys: list of primary key columns for ON CONFLICT clause
    """
    if df.empty:
        print(f"Table {table_name} is empty, skipping load.")
        return
        
    cols = list(df.columns)
    non_keys = [c for c in cols if c not in keys]
    
    print(f"Loading {len(df)} rows to {table_name}...")
    
    with engine.begin() as conn:
        # Pre-count
        res_before = conn.execute(text(f"SELECT COUNT(*) FROM {table_name}")).scalar()
        
        for _, row in df.iterrows():
            val_list = [clean_db_value(v) for v in row]
            placeholders = ", ".join(["%s"] * len(cols))
            col_names = ", ".join(cols)
            key_names = ", ".join(keys)
            
            if non_keys:
                update_clause = ", ".join([f"{c} = EXCLUDED.{c}" for c in non_keys])
                sql = f"""
                    INSERT INTO {table_name} ({col_names})
                    VALUES ({placeholders})
                    ON CONFLICT ({key_names})
                    DO UPDATE SET {update_clause}
                """
            else:
                sql = f"""
                    INSERT INTO {table_name} ({col_names})
                    VALUES ({placeholders})
                    ON CONFLICT ({key_names})
                    DO NOTHING
                """
            conn.exec_driver_sql(sql, tuple(val_list))
            
        res_after = conn.execute(text(f"SELECT COUNT(*) FROM {table_name}")).scalar()
        print(f"  {table_name} count: before={res_before}, after={res_after}")

def load_simple_table(df, table_name, engine, truncate=True):
    """
    Inserts a DataFrame directly into a table. Used for non-upsert tables.
    """
    if df.empty:
        return
        
    with engine.begin() as conn:
        if truncate:
            conn.execute(text(f"TRUNCATE TABLE {table_name} CASCADE"))
            
        cols = list(df.columns)
        placeholders = ", ".join(["%s"] * len(cols))
        col_names = ", ".join(cols)
        sql = f"INSERT INTO {table_name} ({col_names}) VALUES ({placeholders})"
        
        for _, row in df.iterrows():
            val_list = [clean_db_value(v) for v in row]
            conn.exec_driver_sql(sql, tuple(val_list))
            
        count = conn.execute(text(f"SELECT COUNT(*) FROM {table_name}")).scalar()
        print(f"  {table_name} count (truncate-loaded): {count}")

def run_data_quality_checks(engine):
    """
    Performs data quality checks post-load.
    """
    print("\nRunning post-load data quality checks...")
    
    checks_passed = True
    
    with engine.connect() as conn:
        # Check 1: Verify row counts in major tables
        for table in ["dim_company", "dim_year", "fact_profit_loss", "fact_balance_sheet"]:
            cnt = conn.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar()
            if cnt == 0:
                print(f"  [FAIL] Table {table} has 0 records!")
                checks_passed = False
            else:
                print(f"  [PASS] Table {table} contains {cnt} records.")
                
        # Check 2: Orphaned records in fact_profit_loss (foreign key consistency check)
        orphans = conn.execute(text("""
            SELECT COUNT(*) 
            FROM fact_profit_loss f
            LEFT JOIN dim_company c ON f.symbol = c.symbol
            WHERE c.symbol IS NULL
        """)).scalar()
        if orphans > 0:
            print(f"  [FAIL] {orphans} orphaned records found in fact_profit_loss pointing to non-existent companies!")
            checks_passed = False
        else:
            print("  [PASS] Foreign key consistency checks passed (no orphans).")
            
        # Check 3: Check bounds on key ratios
        # e.g., Debt-to-Equity should be non-negative (except in rare negative equity cases)
        negative_assets = conn.execute(text("SELECT COUNT(*) FROM fact_balance_sheet WHERE total_assets < 0")).scalar()
        if negative_assets > 0:
            print(f"  [WARNING] {negative_assets} records have negative total_assets.")
        else:
            print("  [PASS] Balance sheet total assets bounds checks passed.")
            
    if checks_passed:
        print("All data quality checks PASSED.")
    else:
        print("Some data quality checks FAILED. Inspect outputs.")
        sys.exit(1)

def main():
    # Secrets management via decouple with default local fallback
    db_url = config(
        "DATABASE_URL", 
        default="postgresql://postgres:postgres@localhost:5432/bluestock_dw"
    )
    
    print(f"Connecting to database: {db_url.split('@')[-1]}") # print host info only for safety
    
    try:
        # Create database first if not exists (psycopg2 connection)
        # We parse the database name from the URL
        db_name = db_url.split("/")[-1]
        base_url = db_url.replace(f"/{db_name}", "/postgres")
        
        engine_base = create_engine(base_url)
        with engine_base.connect() as conn:
            # Check if database exists
            exists = conn.execute(text(f"SELECT 1 FROM pg_database WHERE datname='{db_name}'")).scalar()
            if not exists:
                conn.execute(text("COMMIT")) # psycopg2 requires no transaction for CREATE DATABASE
                conn.execute(text(f"CREATE DATABASE {db_name}"))
                print(f"Database {db_name} created successfully.")
            else:
                print(f"Database {db_name} already exists.")
        engine_base.dispose()
    except Exception as e:
        print(f"Note on DB creation step: {e}")
        print("Proceeding to connect directly...")

    # Connect to bluestock_dw database
    engine = create_engine(db_url)
    
    # 1. Initialize schema tables
    run_schema_initialization(engine)
    
    # 2. Load Dims
    print("\nLoading Dimension Tables...")
    
    dim_sector = pd.read_csv(os.path.join(CLEAN_DIR, "dim_sector.csv"))
    upsert_dataframe(dim_sector, "dim_sector", engine, keys=["sector_id"])
    
    dim_health_label = pd.read_csv(os.path.join(CLEAN_DIR, "dim_health_label.csv"))
    upsert_dataframe(dim_health_label, "dim_health_label", engine, keys=["label_id"])
    
    dim_company = pd.read_csv(os.path.join(CLEAN_DIR, "dim_company.csv"))
    upsert_dataframe(dim_company, "dim_company", engine, keys=["symbol"])
    
    dim_year = pd.read_csv(os.path.join(CLEAN_DIR, "dim_year.csv"))
    upsert_dataframe(dim_year, "dim_year", engine, keys=["year_id"])
    
    # 3. Load Facts
    print("\nLoading Fact Tables...")
    
    fact_profit_loss = pd.read_csv(os.path.join(CLEAN_DIR, "fact_profit_loss.csv"))
    upsert_dataframe(fact_profit_loss, "fact_profit_loss", engine, keys=["symbol", "year_id"])
    
    fact_balance_sheet = pd.read_csv(os.path.join(CLEAN_DIR, "fact_balance_sheet.csv"))
    upsert_dataframe(fact_balance_sheet, "fact_balance_sheet", engine, keys=["symbol", "year_id"])
    
    fact_cash_flow = pd.read_csv(os.path.join(CLEAN_DIR, "fact_cash_flow.csv"))
    upsert_dataframe(fact_cash_flow, "fact_cash_flow", engine, keys=["symbol", "year_id"])
    
    fact_analysis = pd.read_csv(os.path.join(CLEAN_DIR, "fact_analysis.csv"))
    upsert_dataframe(fact_analysis, "fact_analysis", engine, keys=["symbol", "period_label"])
    
    clean_documents = pd.read_csv(os.path.join(CLEAN_DIR, "clean_documents.csv"))
    upsert_dataframe(clean_documents, "fact_documents", engine, keys=["symbol", "fiscal_year"])
    
    fact_pros_cons = pd.read_csv(os.path.join(CLEAN_DIR, "fact_pros_cons.csv"))
    # fact_pros_cons uses a serial primary key, so we truncate and reload for idempotency
    load_simple_table(fact_pros_cons, "fact_pros_cons", engine, truncate=True)
    
    # 4. Run Quality Checks
    run_data_quality_checks(engine)
    
    engine.dispose()
    print("\nData loading step completed successfully.")

if __name__ == "__main__":
    main()
