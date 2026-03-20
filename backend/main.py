from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import pandas as pd
import numpy as np
import joblib
import requests
from datetime import datetime
from pydantic import BaseModel

app = FastAPI(title="Water Level Monitoring API")

# Setup CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load the trained model
try:
    model = joblib.load("model.pkl")
except Exception as e:
    model = None
    print("Warning: Model could not be loaded. Please ensure model.pkl exists.")

# ThingSpeak config
CHANNEL_ID = "3284542"
READ_API_KEY = "W7VTUWICXQ4NDTTQ"
# Fetch 150 points to ensure we have enough data after resampling
THINGSPEAK_URL = f"https://api.thingspeak.com/channels/{CHANNEL_ID}/feeds.json?api_key={READ_API_KEY}&results=150"

def simple_outlier_correction(signal, z_thresh=3.0, window=50):
    signal = signal.astype(float).interpolate().bfill().ffill()
    rolling_median = signal.rolling(window=window, center=True, min_periods=1).median()
    rolling_mad = (signal - rolling_median).abs().rolling(window=window, center=True, min_periods=1).median()
    rolling_mad = rolling_mad.replace(0, rolling_mad.mean())
    modified_z = 0.6745 * (signal - rolling_median) / rolling_mad
    outliers = np.abs(modified_z) > z_thresh
    corrected = signal.copy()
    corrected[outliers] = rolling_median[outliers]
    return corrected

def preprocess_live_data(df, resample_rule="10s", lowpass_window=3, outlier_window=50):
    g = df.sort_values("Timestamp").copy().set_index("Timestamp")
    
    # Resample
    r = g.resample(resample_rule).agg({"distance": "mean"})
    r["distance"] = r["distance"].interpolate().bfill().ffill()
    
    r["distance_clean"] = simple_outlier_correction(r["distance"], window=outlier_window)
    r["distance_lp"] = r["distance_clean"].rolling(window=lowpass_window, center=True, min_periods=1).mean()
    r["slope"] = r["distance_lp"].diff().fillna(0.0)
    
    final = r.reset_index()
    final = final.dropna(subset=["distance_lp", "slope"]).reset_index(drop=True)
    return final

@app.get("/api/status")
def get_status():
    # Fetch data from ThingSpeak
    try:
        response = requests.get(THINGSPEAK_URL)
        response.raise_for_status()
        data = response.json()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching from ThingSpeak: {str(e)}")
        
    feeds = data.get("feeds", [])
    if not feeds:
        raise HTTPException(status_code=404, detail="No data available from ThingSpeak")
        
    # Extract latest distance and temperature
    latest_feed = feeds[-1]
    current_distance = float(latest_feed.get("field1", 0) or 0)
    current_temp = float(latest_feed.get("field2", 0) or 0)
    
    # Process for prediction
    # model window size is 30, so we need the last 30 resampled points
    df = pd.DataFrame(feeds)
    df["Timestamp"] = pd.to_datetime(df["created_at"])
    df["distance"] = pd.to_numeric(df["field1"], errors="coerce")
    df = df.dropna(subset=["distance", "Timestamp"])
    
    predicted_activity = "Unknown"
    
    if len(df) > 0 and model is not None:
        try:
            proc_df = preprocess_live_data(df)
            if len(proc_df) >= 30:
                # Take the last 30 points
                window_df = proc_df.tail(30)
                levels = window_df["distance_lp"].to_numpy()
                slopes = window_df["slope"].to_numpy()
                X_live = np.concatenate([levels, slopes]).reshape(1, -1)
                
                prediction = model.predict(X_live)[0]
                predicted_activity = prediction.replace("_", " ").title()
            else:
                predicted_activity = "Insufficient Data (Need more readings)"
        except Exception as e:
            print(f"Prediction error: {e}")
            predicted_activity = "Prediction Error"
    
    # Prepare historical data for frontend charts
    historical_data = []
    for feed in feeds[-30:]: # Last 30 readings for the chart
        historical_data.append({
            "timestamp": feed.get("created_at"),
            "distance": float(feed.get("field1", 0) or 0),
            "temperature": float(feed.get("field2", 0) or 0)
        })
        
    return {
        "current_distance": current_distance,
        "current_temperature": current_temp,
        "predicted_activity": predicted_activity,
        "historical_data": historical_data
    }

@app.get("/")
def root():
    return {"message": "Water Level Monitoring API is running"}
