import os
import time

print("=" * 50)
print("Launching Enterprise Sales Dashboard")
print("=" * 50)

# Start FastAPI (No browser)
print("Starting FastAPI...")
os.system("start cmd /k py -m uvicorn api:app --reload")

# Wait for FastAPI to start
time.sleep(3)

# Start Streamlit
print("Starting Streamlit...")
os.system("start cmd /k py -m streamlit run app.py")

print("Everything Started Successfully!")