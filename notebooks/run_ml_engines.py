import nbformat
from nbconvert.preprocessors import ExecutePreprocessor
import os

# Load .env variables into parent process environment so child Jupyter kernel inherits them
env_path = ".env"
if os.path.exists(env_path):
    print("Loading environment variables from .env...")
    with open(env_path, "r") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ[k.strip()] = v.strip()

notebooks = [
    "notebooks/02_health_scoring.ipynb",
    "notebooks/03_anomaly_detection.ipynb",
    "notebooks/04_sector_clustering.ipynb",
    "notebooks/05_peer_comparison.ipynb",
    "notebooks/06_trend_forecasting.ipynb"
]

ep = ExecutePreprocessor(timeout=600, kernel_name="python3")

for nb_path in notebooks:
    print(f"Executing: {nb_path}...")
    try:
        with open(nb_path, "r", encoding="utf-8") as f:
            nb = nbformat.read(f, as_version=4)
            
        ep.preprocess(nb, {"metadata": {"path": "notebooks/"}})
        
        with open(nb_path, "w", encoding="utf-8") as f:
            nbformat.write(nb, f)
        print(f"  Success: {nb_path}")
    except Exception as e:
        print(f"  Error executing {nb_path}: {e}")

print("ML notebooks execution run complete.")
