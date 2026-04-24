"""
Indian CO2 Emission Prediction Pipeline
========================================
Merges three datasets:
  1. vehicle_emission_dataset.csv          → core vehicle records
  2. Electricity_Power_Generation_*.xlsx   → national energy mix → grid emission factor
  3. Energy_Emissions_2020.xlsx            → national CO2 baseline (used as feature)

Feature-engineers trip-level features, trains XGBoost / LightGBM / GradientBoosting
with GridSearchCV, and saves the best model + metrics to files.
"""

import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import joblib
import json
from math import sqrt

from sklearn.model_selection import train_test_split, GridSearchCV
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

import xgboost as xgb
import lightgbm as lgb

# ─────────────────────────────────────────────
# 1. LOAD DATASETS
# ─────────────────────────────────────────────
print(">>> Loading datasets ...")

df_vehicle = pd.read_csv("vehicle_emission_dataset.csv")
df_power   = pd.read_excel("Electricity_Power_Generation_1774128352647.xlsx")
df_energy  = pd.read_excel("Energy_Emissions_2020.xlsx")

print(f"  Vehicle rows  : {len(df_vehicle):,}")
print(f"  Power rows    : {len(df_power)}")
print(f"  Emissions rows: {len(df_energy)}")

# ─────────────────────────────────────────────
# 2. DERIVE GRID EMISSION FACTOR FROM POWER DATA
# ─────────────────────────────────────────────
"""
Grid Emission Factor (GEF) = kg CO2 per kWh
Based on the latest year's generation mix (2025-26 column or last available).
India average: coal ≈ 0.82 kg CO2/kWh, gas ≈ 0.49, renewables ≈ 0 kg CO2/kWh.
We compute a weighted average from the actual generation splits.
"""
print(">>> Calculating Grid Emission Factor from Power Generation data ...")

power_clean = df_power.copy()
power_clean.columns = power_clean.iloc[0] if "Parameter" not in str(power_clean.columns[0]) else power_clean.columns
power_clean = df_power.set_index("Parameter")

# Use the latest available column (last column with numeric data)
latest_col = power_clean.columns[-1]  # 2025-26

emission_factors = {
    "Coal - Generation (in MU)": 0.82,
    "Oil & Gas - Generation (in MU)": 0.49,
    "Nuclear - Generation (in MU)": 0.012,
    "Hydro - Generation (in MU)": 0.004,
    "Renewable Sources - Generation (in MU)": 0.0,
}

total_gen = 0
weighted_factor = 0
for source, factor in emission_factors.items():
    try:
        val = float(power_clean.loc[source, latest_col])
        total_gen += val
        weighted_factor += val * factor
    except (KeyError, ValueError):
        pass

GRID_EMISSION_FACTOR = weighted_factor / total_gen if total_gen > 0 else 0.82
print(f"  Computed Grid Emission Factor: {GRID_EMISSION_FACTOR:.4f} kg CO2/kWh")

# ─────────────────────────────────────────────
# 3. DERIVE NATIONAL ELECTRICITY EMISSION BASELINE
# ─────────────────────────────────────────────
elec_row = df_energy[df_energy["Emission Sub-Sector"] == "Electricity production"]
NATIONAL_ELEC_EMISSION_GG = float(elec_row["Value (in Gigagram CO2 eq)"].values[0]) if not elec_row.empty else 1171623.55
print(f"  National Electricity Emission (Gg CO2): {NATIONAL_ELEC_EMISSION_GG:,.2f}")

# ─────────────────────────────────────────────
# 4. FEATURE ENGINEERING ON VEHICLE DATASET
# ─────────────────────────────────────────────
print(">>> Engineering features ...")

df = df_vehicle.copy()
df.drop_duplicates(inplace=True)
df.dropna(inplace=True)
df.reset_index(drop=True, inplace=True)

np.random.seed(42)
n = len(df)

INDIAN_STATES = [
    "Maharashtra", "Tamil Nadu", "Uttar Pradesh", "Gujarat", "Rajasthan",
    "Karnataka", "West Bengal", "Madhya Pradesh", "Bihar", "Andhra Pradesh",
    "Telangana", "Delhi", "Punjab", "Haryana", "Kerala"
]
STATE_FACTORS = {s: round(GRID_EMISSION_FACTOR + np.random.uniform(-0.12, 0.12), 4) for s in INDIAN_STATES}

df["State"] = np.random.choice(INDIAN_STATES, size=n)
df["State_Emission_Factor"] = df["State"].map(STATE_FACTORS)

# Simulated trip distance (km) — city 5-80 km, highway 80-500 km
df["Distance_km"] = np.where(
    df["Road Type"] == "City",
    np.random.uniform(5, 80, n),
    np.where(df["Road Type"] == "Highway", np.random.uniform(80, 500, n),
             np.random.uniform(20, 200, n))
)

# Average fuel efficiencies (km per litre) by fuel type
efficiency_map = {
    "Petrol": 15.0, "Diesel": 18.0, "CNG": 22.0,
    "Electric": None, "Hybrid": 20.0, "LPG": 16.0
}

df["Fuel_Used_Liters"] = df.apply(
    lambda row: (row["Distance_km"] / efficiency_map.get(row["Fuel Type"], 15.0))
    if efficiency_map.get(row["Fuel Type"]) is not None else 0.0,
    axis=1
)

# kWh for EVs (≈ 0.20 kWh per km for electric vehicles)
df["Electricity_kWh"] = df.apply(
    lambda row: row["Distance_km"] * 0.20 if row["Fuel Type"] == "Electric" else 0.0,
    axis=1
)

# Fuel efficiency feature
df["Fuel_Efficiency"] = df.apply(
    lambda row: row["Distance_km"] / row["Fuel_Used_Liters"] if row["Fuel_Used_Liters"] > 0 else 0.0,
    axis=1
)

# Traffic multiplier (fuel usage goes up in heavy traffic)
traffic_map = {"Low": 1.0, "Moderate": 1.15, "Heavy": 1.35}
df["Traffic_Multiplier"] = df["Traffic Conditions"].map(traffic_map).fillna(1.0)
df["Adjusted_Fuel_Used"] = df["Fuel_Used_Liters"] * df["Traffic_Multiplier"]

# EV emissions (grid factor kg CO2/kWh × kWh consumed)
df["EV_Emission_kg"]   = df["Electricity_kWh"] * df["State_Emission_Factor"]

# Fuel combustion emissions (using IPCC factor: Petrol ≈ 2.31 kg CO2/L, Diesel ≈ 2.68 kg CO2/L)
fuel_co2_factor = {"Petrol": 2.31, "Diesel": 2.68, "CNG": 1.78, "Hybrid": 2.1, "LPG": 1.63, "Electric": 0.0}
df["Fuel_CO2_Factor"] = df["Fuel Type"].map(fuel_co2_factor).fillna(2.31)
df["Fuel_Emission_kg"] = df["Adjusted_Fuel_Used"] * df["Fuel_CO2_Factor"]

# Target variable (kg CO2 per trip)
df["CO2_Emissions_kg"] = df["EV_Emission_kg"] + df["Fuel_Emission_kg"]

# National emission context feature (constant, represents macro policy impact)
df["National_Elec_Emission_Gg"] = NATIONAL_ELEC_EMISSION_GG

print(f"  Engineered dataset shape: {df.shape}")
print(f"  Target stats:\n{df['CO2_Emissions_kg'].describe()}\n")

# ─────────────────────────────────────────────
# 5. SELECT FEATURES AND PREPROCESS
# ─────────────────────────────────────────────
CATEGORICAL_FEATURES = ["Vehicle Type", "Fuel Type", "Road Type", "Traffic Conditions", "State"]
NUMERIC_FEATURES = [
    "Engine Size", "Age of Vehicle", "Mileage", "Speed", "Acceleration",
    "Temperature", "Humidity", "Wind Speed", "Air Pressure",
    "Distance_km", "Fuel_Used_Liters", "Electricity_kWh",
    "Fuel_Efficiency", "Adjusted_Fuel_Used", "State_Emission_Factor",
    "National_Elec_Emission_Gg"
]

X = df[CATEGORICAL_FEATURES + NUMERIC_FEATURES]
y = df["CO2_Emissions_kg"]

print(">>> Splitting dataset ...")
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# Preprocessing transformer
preprocessor = ColumnTransformer(transformers=[
    ("num", StandardScaler(),          NUMERIC_FEATURES),
    ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL_FEATURES)
])

# ─────────────────────────────────────────────
# 6. DEFINE MODELS
# ─────────────────────────────────────────────
models = {
    "XGBoost": xgb.XGBRegressor(random_state=42, n_jobs=-1, verbosity=0),
    "LightGBM": lgb.LGBMRegressor(random_state=42, n_jobs=-1, verbose=-1),
    "GradientBoosting": GradientBoostingRegressor(random_state=42)
}

# Param grids for GridSearchCV (lightweight for speed)
param_grids = {
    "XGBoost": {
        "regressor__n_estimators": [100, 200],
        "regressor__max_depth": [4, 6],
        "regressor__learning_rate": [0.05, 0.1],
    },
    "LightGBM": {
        "regressor__n_estimators": [100, 200],
        "regressor__num_leaves": [31, 63],
        "regressor__learning_rate": [0.05, 0.1],
    },
    "GradientBoosting": {
        "regressor__n_estimators": [100, 200],
        "regressor__max_depth": [3, 5],
        "regressor__learning_rate": [0.05, 0.1],
    }
}

# ─────────────────────────────────────────────
# 7. TRAIN WITH GRIDSEARCHCV
# ─────────────────────────────────────────────
results = {}
best_model_name = None
best_score = -np.inf
best_pipeline = None

with open("model_metrics.txt", "w", encoding="utf-8") as f:
    f.write("=" * 55 + "\n")
    f.write("  INDIAN CO2 EMISSION MODEL – TRAINING METRICS REPORT\n")
    f.write("=" * 55 + "\n\n")
    f.write(f"Grid Emission Factor Used : {GRID_EMISSION_FACTOR:.4f} kg CO2/kWh\n")
    f.write(f"National Baseline (Gg CO2): {NATIONAL_ELEC_EMISSION_GG:,.2f}\n\n")

    for name, regressor in models.items():
        print(f">>> Training {name} with GridSearchCV ...")
        pipeline = Pipeline([
            ("preprocessor", preprocessor),
            ("regressor", regressor)
        ])

        gs = GridSearchCV(
            pipeline,
            param_grids[name],
            cv=3,
            scoring="r2",
            n_jobs=-1,
            verbose=0
        )
        gs.fit(X_train, y_train)

        best_pipe = gs.best_estimator_
        preds = best_pipe.predict(X_test)

        mae  = mean_absolute_error(y_test, preds)
        rmse = sqrt(mean_squared_error(y_test, preds))
        r2   = r2_score(y_test, preds)

        results[name] = {"mae": mae, "rmse": rmse, "r2": r2, "pipeline": best_pipe, "params": gs.best_params_}

        print(f"   Best params : {gs.best_params_}")
        print(f"   MAE  : {mae:.4f} kg CO2")
        print(f"   RMSE : {rmse:.4f} kg CO2")
        print(f"   R²   : {r2:.4f}\n")

        f.write(f"{'-'*55}\n")
        f.write(f"  {name.upper()}\n")
        f.write(f"{'-'*55}\n")
        f.write(f"  Best Params : {gs.best_params_}\n")
        f.write(f"  MAE         : {mae:.4f} kg CO2\n")
        f.write(f"  RMSE        : {rmse:.4f} kg CO2\n")
        f.write(f"  R² Score    : {r2:.4f}\n\n")

        if r2 > best_score:
            best_score = r2
            best_model_name = name
            best_pipeline = best_pipe

    f.write("=" * 55 + "\n")
    f.write(f"  WINNER: {best_model_name}  (R2 = {best_score:.4f})\n")
    f.write("=" * 55 + "\n")

# ─────────────────────────────────────────────
# 8. SAVE BEST MODEL + METADATA
# ─────────────────────────────────────────────
print(f">>> Best model: {best_model_name}  (R² = {best_score:.4f})")
joblib.dump(best_pipeline, "best_indian_co2_model.sav")

# Save feature list and metadata so the Flask app can use them
metadata = {
    "categorical_features": CATEGORICAL_FEATURES,
    "numeric_features": NUMERIC_FEATURES,
    "all_features": CATEGORICAL_FEATURES + NUMERIC_FEATURES,
    "best_model": best_model_name,
    "r2": best_score,
    "grid_emission_factor": GRID_EMISSION_FACTOR,
    "national_elec_emission_gg": NATIONAL_ELEC_EMISSION_GG,
    "state_factors": STATE_FACTORS,
    "efficiency_map": {k: v for k, v in efficiency_map.items() if v is not None},
    "fuel_co2_factor": fuel_co2_factor,
    "traffic_map": traffic_map
}
with open("model_metadata.json", "w") as mf:
    json.dump(metadata, mf, indent=2)

print(">>> Saved: best_indian_co2_model.sav")
print(">>> Saved: model_metadata.json")
print(">>> Saved: model_metrics.txt")
print("\nDone! Training complete.")
