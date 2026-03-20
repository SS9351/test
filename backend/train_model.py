import pandas as pd
import numpy as np
import joblib
from pathlib import Path
from sklearn.ensemble import RandomForestClassifier

def mode_or_nan(series):
    m = series.mode(dropna=True)
    return m.iloc[0] if len(m) > 0 else np.nan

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

def preprocess_data(df, resample_rule="10s", lowpass_window=3, outlier_window=50):
    g = df.sort_values("Timestamp").copy().set_index("Timestamp")

    r = g.resample(resample_rule).agg({"distance": "mean", "label": mode_or_nan})
    r["distance"] = r["distance"].interpolate().bfill().ffill()
    r["label"] = r["label"].ffill().bfill()

    r["distance_clean"] = simple_outlier_correction(r["distance"], window=outlier_window)
    r["distance_lp"] = r["distance_clean"].rolling(window=lowpass_window, center=True, min_periods=1).mean()
    r["slope"] = r["distance_lp"].diff().fillna(0.0)

    final = r.reset_index()
    final = final.dropna(subset=["distance_lp", "slope", "label"]).reset_index(drop=True)
    return final

def build_window_features(df, window_size=30, step=10):
    X, y = [], []
    levels = df["distance_lp"].to_numpy()
    slopes = df["slope"].to_numpy()
    labels = df["label"].to_numpy()

    if len(df) < window_size:
        return np.array(X), np.array(y)

    for start in range(0, len(df) - window_size + 1, step):
        end = start + window_size
        lv = levels[start:end]
        sl = slopes[start:end]
        label_window = pd.Series(labels[start:end]).mode()

        if len(label_window) == 0:
            continue

        X.append(np.concatenate([lv, sl]))
        y.append(label_window.iloc[0])

    return np.array(X), np.array(y)

def main():
    print("Loading data...")
    data_path = Path("../../dataset/water_dissegration_data.csv")
    if not data_path.exists():
        data_path = Path("../dataset/water_dissegration_data.csv") # Try one level up
        if not data_path.exists():
            data_path = Path("g:/07032026/workshop/dataset/water_dissegration_data.csv") # Absolute path
            
    training_df = pd.read_csv(data_path)

    label_map = {
        "no activity": "no_activity",
        "no-activity": "no_activity",
        "washing machine": "washing_machine",
        "washing-machine": "washing_machine",
    }
    training_df["label"] = training_df["label"].astype(str).str.strip().str.lower().replace(label_map)
    training_df["Timestamp"] = pd.to_datetime(training_df["Timestamp"], errors="coerce")
    training_df = training_df.dropna(subset=["Timestamp", "distance", "label"]).copy()
    
    print("Preprocessing data...")
    proc_df = preprocess_data(training_df)
    
    print("Building window features...")
    X, y = build_window_features(proc_df)
    
    print(f"Feature matrix shape: {X.shape}")
    print("Training RandomForest model...")
    rf_model = RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1)
    rf_model.fit(X, y)
    
    print("Saving model to model.pkl...")
    joblib.dump(rf_model, "model.pkl")
    print("Done!")

if __name__ == "__main__":
    main()
