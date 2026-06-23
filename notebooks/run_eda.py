import nbformat
from nbconvert.preprocessors import ExecutePreprocessor
import os

notebook_path = "notebooks/01_eda.ipynb"
print(f"Reading notebook from {notebook_path}...")
with open(notebook_path, "r", encoding="utf-8") as f:
    nb = nbformat.read(f, as_version=4)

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

print("Executing notebook cells inside the virtual environment...")
ep = ExecutePreprocessor(timeout=600, kernel_name="python3")
# The path option ensures plots and local assets are saved in the notebooks directory
ep.preprocess(nb, {"metadata": {"path": "notebooks/"}})

print(f"Saving populated notebook to {notebook_path}...")
with open(notebook_path, "w", encoding="utf-8") as f:
    nbformat.write(nb, f)

print("Notebook executed successfully.")
