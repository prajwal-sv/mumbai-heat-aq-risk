import os
import subprocess
import sys

# make sure the folders exist
for folder in ["data/raw", "data/clean", "models_saved"]:
    os.makedirs(folder, exist_ok=True)

# step 2 is not here: run it only when you want to change the stations
steps = [
    "pipeline/step1_find_stations.py",
    "pipeline/step3_download_data.py",
    "pipeline/step4_clean_data.py",
    "pipeline/step5_test_forecast.py",
]

for step in steps:
    print("\n=== Running", step)
    result = subprocess.run([sys.executable, step])
    if result.returncode != 0:
        sys.exit(f"Stopped: {step} failed")

print("\nDone. Start the app with: streamlit run app/Home.py")
