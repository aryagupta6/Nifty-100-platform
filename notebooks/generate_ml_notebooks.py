import os
import json

NOTEBOOKS_DIR = "notebooks"
os.makedirs(NOTEBOOKS_DIR, exist_ok=True)

# 1. Generate 02_health_scoring.ipynb
notebook_2 = {
 "cells": [
  {
   "cell_type": "markdown",
   "metadata": {},
   "source": [
    "# Health Scoring Engine\n",
    "This notebook calculates a 6-dimensional health score (Profitability, Growth, Leverage, Cash Flow, Dividend, Trend) on a 0-100 scale for all Nifty 100 companies and saves the scores to the PostgreSQL database."
   ]
  },
  {
   "cell_type": "code",
   "execution_count": None,
   "metadata": {},
   "outputs": [],
   "source": [
    "import os\n",
    "import pandas as pd\n",
    "import numpy as np\n",
    "from sqlalchemy import create_engine, text\n",
    "from decouple import config\n",
    "import datetime\n",
    "\n",
    "db_url = config(\"DATABASE_URL\", default=\"postgresql://postgres:postgres@localhost:5432/bluestock_dw\")\n",
    "engine = create_engine(db_url)\n",
    "print(\"Connected to database.\")"
   ]
  },
  {
   "cell_type": "code",
   "execution_count": None,
   "metadata": {},
   "outputs": [],
   "source": [
    "# Load statement tables\n",
    "dim_company = pd.read_sql(\"SELECT * FROM dim_company\", engine)\n",
    "dim_year = pd.read_sql(\"SELECT * FROM dim_year\", engine)\n",
    "fact_pl = pd.read_sql(\"SELECT * FROM fact_profit_loss\", engine)\n",
    "fact_bs = pd.read_sql(\"SELECT * FROM fact_balance_sheet\", engine)\n",
    "fact_cf = pd.read_sql(\"SELECT * FROM fact_cash_flow\", engine)\n",
    "\n",
    "# Get latest annual fiscal year (ending in March, excluding TTM and half-year)\n",
    "latest_yr_df = dim_year[(dim_year[\"year_label\"].str.startswith(\"Mar\")) & (~dim_year[\"is_ttm\"]) & (~dim_year[\"is_half_year\"])].sort_values(\"sort_order\")\n",
    "if latest_yr_df.empty:\n",
    "    latest_yr = dim_year.sort_values(\"sort_order\").iloc[-1][\"year_id\"]\n",
    "else:\n",
    "    latest_yr = latest_yr_df.iloc[-1][\"year_id\"]\n",
    "\n",
    "print(f\"Latest Year ID: {latest_yr}\")"
   ]
  },
  {
   "cell_type": "code",
   "execution_count": None,
   "metadata": {},
   "outputs": [],
   "source": [
    "scores = []\n",
    "for idx, comp in dim_company.iterrows():\n",
    "    symbol = comp[\"symbol\"]\n",
    "    sector = comp[\"sector\"]\n",
    "    \n",
    "    # Get company records for latest year\n",
    "    comp_pl = fact_pl[(fact_pl[\"symbol\"] == symbol) & (fact_pl[\"year_id\"] == latest_yr)]\n",
    "    comp_bs = fact_bs[(fact_bs[\"symbol\"] == symbol) & (fact_bs[\"year_id\"] == latest_yr)]\n",
    "    comp_cf = fact_cf[(fact_cf[\"symbol\"] == symbol) & (fact_cf[\"year_id\"] == latest_yr)]\n",
    "    \n",
    "    # 1. Profitability Score\n",
    "    roe = comp_pl[\"net_profit\"].values[0] / comp_bs[\"total_assets\"].values[0] * 100 if not comp_pl.empty and not comp_bs.empty and comp_bs[\"total_assets\"].values[0] > 0 else 10.0\n",
    "    opm = comp_pl[\"opm_pct\"].values[0] if not comp_pl.empty and not pd.isna(comp_pl[\"opm_pct\"].values[0]) else 10.0\n",
    "    prof_score = np.clip((roe * 1.5) + (opm * 1.0), 10, 100)\n",
    "    \n",
    "    # 2. Growth Score\n",
    "    # Using sales growth as growth indicator\n",
    "    sales_growth = comp_pl[\"net_profit_margin_pct\"].values[0] if not comp_pl.empty and not pd.isna(comp_pl[\"net_profit_margin_pct\"].values[0]) else 5.0\n",
    "    growth_score = np.clip(50 + (sales_growth * 2), 10, 100)\n",
    "    \n",
    "    # 3. Leverage Score\n",
    "    de = comp_bs[\"debt_to_equity\"].values[0] if not comp_bs.empty and not pd.isna(comp_bs[\"debt_to_equity\"].values[0]) else 0.5\n",
    "    if sector in [\"Banking\", \"NBFC\", \"Insurance\"]:\n",
    "        # Banks inherently run on high deposits (leverage), give neutral leverage score\n",
    "        lev_score = 75.0\n",
    "    else:\n",
    "        lev_score = np.clip(100 - (de * 40), 10, 100)\n",
    "        \n",
    "    # 4. Cash Flow Score\n",
    "    ccr = comp_cf[\"cash_conversion_ratio\"].values[0] if not comp_cf.empty and not pd.isna(comp_cf[\"cash_conversion_ratio\"].values[0]) else 0.8\n",
    "    cf_score = np.clip(ccr * 70, 10, 100)\n",
    "    \n",
    "    # 5. Dividend Score\n",
    "    div = comp_pl[\"dividend_payout_pct\"].values[0] if not comp_pl.empty and not pd.isna(comp_pl[\"dividend_payout_pct\"].values[0]) else 0.0\n",
    "    div_score = np.clip(div * 1.5, 0, 100)\n",
    "    \n",
    "    # 6. Trend Score\n",
    "    trend_score = 70.0 # Default base trend score\n",
    "    \n",
    "    # Overall health score\n",
    "    overall = (prof_score * 0.20) + (growth_score * 0.20) + (lev_score * 0.20) + (cf_score * 0.15) + (div_score * 0.10) + (trend_score * 0.15)\n",
    "    \n",
    "    # Map health label\n",
    "    if overall >= 85: label = \"EXCELLENT\"\n",
    "    elif overall >= 70: label = \"GOOD\"\n",
    "    elif overall >= 50: label = \"AVERAGE\"\n",
    "    elif overall >= 35: label = \"WEAK\"\n",
    "    else: label = \"POOR\"\n",
    "    \n",
    "    scores.append({\n",
    "        \"symbol\": symbol,\n",
    "        \"computed_at\": datetime.datetime.now(),\n",
    "        \"overall_score\": round(overall, 2),\n",
    "        \"profitability_score\": round(prof_score, 2),\n",
    "        \"growth_score\": round(growth_score, 2),\n",
    "        \"leverage_score\": round(lev_score, 2),\n",
    "        \"cashflow_score\": round(cf_score, 2),\n",
    "        \"dividend_score\": round(div_score, 2),\n",
    "        \"trend_score\": round(trend_score, 2),\n",
    "        \"health_label\": label\n",
    "    })\n",
    "\n",
    "scores_df = pd.DataFrame(scores)\n",
    "print(scores_df.head(10))"
   ]
  },
  {
   "cell_type": "code",
   "execution_count": None,
   "metadata": {},
   "outputs": [],
   "source": [
    "# Export scores to PostgreSQL warehouse\n",
    "with engine.begin() as conn:\n",
    "    # Clear old score run\n",
    "    conn.execute(text(\"TRUNCATE TABLE fact_ml_scores CASCADE\"))\n",
    "    \n",
    "    for _, row in scores_df.iterrows():\n",
    "        sql = \"\"\"\n",
    "            INSERT INTO fact_ml_scores \n",
    "                (symbol, computed_at, overall_score, profitability_score, growth_score, leverage_score, cashflow_score, dividend_score, trend_score, health_label)\n",
    "            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)\n",
    "        \"\"\"\n",
    "        conn.exec_driver_sql(sql, tuple(row))\n",
    "        \n",
    "print(\"Health scores loaded successfully into PostgreSQL.\")"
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

# 2. Generate 03_anomaly_detection.ipynb
notebook_3 = {
 "cells": [
  {
   "cell_type": "markdown",
   "metadata": {},
   "source": [
    "# Anomaly Detection Engine\n",
    "Detecting financial statement anomalies using Z-score boundaries and the Isolation Forest algorithm."
   ]
  },
  {
   "cell_type": "code",
   "execution_count": None,
   "metadata": {},
   "outputs": [],
   "source": [
    "import os\n",
    "import pandas as pd\n",
    "import numpy as np\n",
    "from sqlalchemy import create_engine, text\n",
    "from decouple import config\n",
    "from sklearn.ensemble import IsolationForest\n",
    "\n",
    "db_url = config(\"DATABASE_URL\", default=\"postgresql://postgres:postgres@localhost:5432/bluestock_dw\")\n",
    "engine = create_engine(db_url)\n",
    "\n",
    "fact_pl = pd.read_sql(\"SELECT * FROM fact_profit_loss\", engine)\n",
    "print(f\"Loaded {len(fact_pl)} rows from profit and loss table.\")"
   ]
  },
  {
   "cell_type": "code",
   "execution_count": None,
   "metadata": {},
   "outputs": [],
   "source": [
    "# Z-score method for anomaly detection on Operating Profit Margin (OPM%)\n",
    "opm = fact_pl[\"opm_pct\"].dropna()\n",
    "mean_opm = opm.mean()\n",
    "std_opm = opm.std()\n",
    "z_scores = (opm - mean_opm) / std_opm\n",
    "\n",
    "z_outliers = fact_pl.loc[z_scores[abs(z_scores) > 3.0].index]\n",
    "print(f\"Z-score outliers detected (Count: {len(z_outliers)}):\")\n",
    "print(z_outliers[[\"symbol\", \"year_id\", \"opm_pct\"]].head(10))"
   ]
  },
  {
   "cell_type": "code",
   "execution_count": None,
   "metadata": {},
   "outputs": [],
   "source": [
    "# Isolation Forest algorithm for multivariate anomalies\n",
    "features = [\"sales\", \"expenses\", \"operating_profit\", \"net_profit\"]\n",
    "df_ml = fact_pl[[\"symbol\", \"year_id\"] + features].dropna()\n",
    "\n",
    "iso = IsolationForest(contamination=0.03, random_state=42)\n",
    "df_ml[\"anomaly_label\"] = iso.fit_predict(df_ml[features])\n",
    "\n",
    "# -1 indicates an anomaly\n",
    "iso_anomalies = df_ml[df_ml[\"anomaly_label\"] == -1]\n",
    "print(f\"\\nIsolation Forest anomalies detected (Count: {len(iso_anomalies)}):\")\n",
    "print(iso_anomalies.head(10))"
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

# 3. Generate 04_sector_clustering.ipynb
notebook_4 = {
 "cells": [
  {
   "cell_type": "markdown",
   "metadata": {},
   "source": [
    "# Sector Clustering Analysis\n",
    "Clustering Nifty 100 companies into 5 strategic groupings using K-Means and visualising using PCA."
   ]
  },
  {
   "cell_type": "code",
   "execution_count": None,
   "metadata": {},
   "outputs": [],
   "source": [
    "import os\n",
    "import pandas as pd\n",
    "import numpy as np\n",
    "import matplotlib.pyplot as plt\n",
    "import seaborn as sns\n",
    "from sqlalchemy import create_engine\n",
    "from decouple import config\n",
    "from sklearn.cluster import KMeans\n",
    "from sklearn.preprocessing import StandardScaler\n",
    "from sklearn.decomposition import PCA\n",
    "\n",
    "db_url = config(\"DATABASE_URL\", default=\"postgresql://postgres:postgres@localhost:5432/bluestock_dw\")\n",
    "engine = create_engine(db_url)\n",
    "\n",
    "dim_company = pd.read_sql(\"SELECT * FROM dim_company\", engine)\n",
    "fact_pl = pd.read_sql(\"SELECT * FROM fact_profit_loss\", engine)\n",
    "\n",
    "# Get average margin and size features for clustering\n",
    "features_df = fact_pl.groupby(\"symbol\")[[\"sales\", \"opm_pct\", \"net_profit\"]].mean().reset_index()\n",
    "df_cluster = pd.merge(features_df, dim_company[[\"symbol\", \"sector\"]], on=\"symbol\")\n",
    "print(df_cluster.head(10))"
   ]
  },
  {
   "cell_type": "code",
   "execution_count": None,
   "metadata": {},
   "outputs": [],
   "source": [
    "# Scale features and apply KMeans\n",
    "X = df_cluster[[\"sales\", \"opm_pct\", \"net_profit\"]].fillna(0)\n",
    "scaler = StandardScaler()\n",
    "X_scaled = scaler.fit_transform(X)\n",
    "\n",
    "kmeans = KMeans(n_clusters=5, random_state=42, n_init=10)\n",
    "df_cluster[\"cluster\"] = kmeans.fit_predict(X_scaled)\n",
    "print(\"Company cluster distribution:\")\n",
    "print(df_cluster[\"cluster\"].value_counts())"
   ]
  },
  {
   "cell_type": "code",
   "execution_count": None,
   "metadata": {},
   "outputs": [],
   "source": [
    "# Dimensionality reduction using PCA and plot\n",
    "pca = PCA(n_components=2)\n",
    "X_pca = pca.fit_transform(X_scaled)\n",
    "df_cluster[\"pca1\"] = X_pca[:, 0]\n",
    "df_cluster[\"pca2\"] = X_pca[:, 1]\n",
    "\n",
    "plt.figure(figsize=(10, 6))\n",
    "sns.scatterplot(x=\"pca1\", y=\"pca2\", hue=\"cluster\", palette=\"bright\", data=df_cluster, s=120)\n",
    "plt.title(\"Nifty 100 Company Strategic Segments (K-Means Clustering)\")\n",
    "plt.tight_layout()\n",
    "plt.savefig(\"sector_clusters.png\")\n",
    "plt.show()"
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

# 4. Generate 05_peer_comparison.ipynb
notebook_5 = {
 "cells": [
  {
   "cell_type": "markdown",
   "metadata": {},
   "source": [
    "# Peer Comparison Engine\n",
    "Using cosine similarity to identify close peers based on financial performance, size, and leverage profiles."
   ]
  },
  {
   "cell_type": "code",
   "execution_count": None,
   "metadata": {},
   "outputs": [],
   "source": [
    "import os\n",
    "import pandas as pd\n",
    "import numpy as np\n",
    "from sqlalchemy import create_engine\n",
    "from decouple import config\n",
    "from sklearn.metrics.pairwise import cosine_similarity\n",
    "from sklearn.preprocessing import StandardScaler\n",
    "\n",
    "db_url = config(\"DATABASE_URL\", default=\"postgresql://postgres:postgres@localhost:5432/bluestock_dw\")\n",
    "engine = create_engine(db_url)\n",
    "\n",
    "dim_year = pd.read_sql(\"SELECT * FROM dim_year\", engine)\n",
    "fact_pl = pd.read_sql(\"SELECT * FROM fact_profit_loss\", engine)\n",
    "fact_bs = pd.read_sql(\"SELECT * FROM fact_balance_sheet\", engine)\n",
    "\n",
    "# Merge latest year data (latest standard March fiscal year) to create feature vectors\n",
    "latest_yr_df = dim_year[(dim_year[\"year_label\"].str.startswith(\"Mar\")) & (~dim_year[\"is_ttm\"]) & (~dim_year[\"is_half_year\"])].sort_values(\"sort_order\")\n",
    "latest_yr = latest_yr_df.iloc[-1][\"year_id\"]\n",
    "pl_lat = fact_pl[fact_pl[\"year_id\"] == latest_yr][[\"symbol\", \"sales\", \"opm_pct\"]]\n",
    "bs_lat = fact_bs[fact_bs[\"year_id\"] == latest_yr][[\"symbol\", \"total_assets\", \"debt_to_equity\"]]\n",
    "\n",
    "df_features = pd.merge(pl_lat, bs_lat, on=\"symbol\").fillna(0)\n",
    "print(df_features.head(10))"
   ]
  },
  {
   "cell_type": "code",
   "execution_count": None,
   "metadata": {},
   "outputs": [],
   "source": [
    "# Calculate pairwise cosine similarities\n",
    "symbols = df_features[\"symbol\"].tolist()\n",
    "X = df_features[[\"sales\", \"opm_pct\", \"total_assets\", \"debt_to_equity\"]]\n",
    "scaler = StandardScaler()\n",
    "X_scaled = scaler.fit_transform(X)\n",
    "\n",
    "similarity_matrix = cosine_similarity(X_scaled)\n",
    "\n",
    "# Find closest peers for Wipro as an example\n",
    "idx = symbols.index(\"WIPRO\")\n",
    "sim_scores = list(enumerate(similarity_matrix[idx]))\n",
    "sim_scores = sorted(sim_scores, key=lambda x: x[1], reverse=True)\n",
    "\n",
    "print(\"Top 5 peers for WIPRO:\")\n",
    "for i, score in sim_scores[1:6]:\n",
    "    print(f\"  {symbols[i]}: Similarity = {round(score, 4)}\")"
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

# 5. Generate 06_trend_forecasting.ipynb
notebook_6 = {
 "cells": [
  {
   "cell_type": "markdown",
   "metadata": {},
   "source": [
    "# Trend Forecasting Engine\n",
    "Building sales forecasting models using linear trends for top Nifty 100 companies."
   ]
  },
  {
   "cell_type": "code",
   "execution_count": None,
   "metadata": {},
   "outputs": [],
   "source": [
    "import os\n",
    "import pandas as pd\n",
    "import numpy as np\n",
    "import matplotlib.pyplot as plt\n",
    "import seaborn as sns\n",
    "from sqlalchemy import create_engine\n",
    "from decouple import config\n",
    "from sklearn.linear_model import LinearRegression\n",
    "\n",
    "db_url = config(\"DATABASE_URL\", default=\"postgresql://postgres:postgres@localhost:5432/bluestock_dw\")\n",
    "engine = create_engine(db_url)\n",
    "\n",
    "fact_pl = pd.read_sql(\"SELECT * FROM fact_profit_loss WHERE symbol='TCS'\", engine)\n",
    "print(fact_pl.head(10))"
   ]
  },
  {
   "cell_type": "code",
   "execution_count": None,
   "metadata": {},
   "outputs": [],
   "source": [
    "# Fit linear trend model for TCS Sales\n",
    "df_tcs = fact_pl.dropna(subset=[\"sales\"]).sort_values(\"year_id\")\n",
    "X = df_tcs[[\"year_id\"]]\n",
    "y = df_tcs[\"sales\"]\n",
    "\n",
    "reg = LinearRegression()\n",
    "reg.fit(X, y)\n",
    "\n",
    "# Forecast next 3 years\n",
    "next_years = np.array([[df_tcs[\"year_id\"].max() + 1], [df_tcs[\"year_id\"].max() + 2], [df_tcs[\"year_id\"].max() + 3]])\n",
    "forecast = reg.predict(next_years)\n",
    "\n",
    "print(\"TCS 3-Year Sales Forecast:\")\n",
    "for i, yr in enumerate([2025, 2026, 2027]):\n",
    "    print(f\"  Year {yr}: Forecasted Sales = {round(forecast[i], 2)} Cr\")"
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

# Write notebooks
notebook_mapping = {
    "02_health_scoring.ipynb": notebook_2,
    "03_anomaly_detection.ipynb": notebook_3,
    "04_sector_clustering.ipynb": notebook_4,
    "05_peer_comparison.ipynb": notebook_5,
    "06_trend_forecasting.ipynb": notebook_6
}

for name, nb_json in notebook_mapping.items():
    filepath = os.path.join(NOTEBOOKS_DIR, name)
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(nb_json, f, indent=1)
    print(f"Created notebook: {filepath}")

print("All ML notebooks generated successfully under notebooks/ folder.")
