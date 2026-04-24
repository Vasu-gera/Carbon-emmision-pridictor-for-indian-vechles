from pathlib import Path

from flask import Flask, request, jsonify, render_template
import pandas as pd
import numpy as np
import joblib
import json

BASE_DIR = Path(__file__).resolve().parent

app = Flask(
    __name__,
    template_folder=str(BASE_DIR / "templates"),
    static_folder=str(BASE_DIR / "static"),
)

# Load model and metadata once at startup
model = joblib.load(BASE_DIR / "best_indian_co2_model.sav")
with open(BASE_DIR / "model_metadata.json", encoding="utf-8") as f:
    META = json.load(f)

GRID_EF            = META["grid_emission_factor"]
NATIONAL_EE        = META["national_elec_emission_gg"]
STATE_FACTORS      = META["state_factors"]
EFFICIENCY_MAP     = META["efficiency_map"]
FUEL_CO2_FACTOR    = META["fuel_co2_factor"]
TRAFFIC_MAP        = META["traffic_map"]
CATEGORICAL_FEATS  = META["categorical_features"]
NUMERIC_FEATS      = META["numeric_features"]


@app.route("/")
def home():
    return render_template(
        "index.html",
        states=sorted(STATE_FACTORS.keys()),
        vehicle_types=["Car", "Motorcycle", "Bus", "Truck", "Van", "SUV"],
        fuel_types=list(FUEL_CO2_FACTOR.keys()),
        road_types=["City", "Highway", "Rural"],
        traffic_types=list(TRAFFIC_MAP.keys()),
    )


@app.route("/predict", methods=["POST"])
def predict():
    try:
        d = request.json

        vehicle_type      = d.get("vehicle_type", "Car")
        fuel_type         = d.get("fuel_type", "Petrol")
        road_type         = d.get("road_type", "City")
        traffic_cond      = d.get("traffic_conditions", "Moderate")
        state             = d.get("state", "Maharashtra")
        distance_km       = float(d.get("distance_km", 20))
        engine_size       = float(d.get("engine_size", 2.0))
        speed             = float(d.get("speed", 50))
        temperature       = float(d.get("temperature", 25))
        age_of_vehicle    = int(d.get("age_of_vehicle", 5))
        mileage           = float(d.get("mileage", 50000))

        # Computed features
        efficiency = EFFICIENCY_MAP.get(fuel_type, 15.0) if fuel_type != "Electric" else None
        fuel_used  = (distance_km / efficiency) if efficiency else 0.0
        elec_kwh   = distance_km * 0.20 if fuel_type == "Electric" else 0.0

        fuel_efficiency   = (distance_km / fuel_used) if fuel_used > 0 else 0.0
        traffic_mult      = TRAFFIC_MAP.get(traffic_cond, 1.0)
        adjusted_fuel     = fuel_used * traffic_mult
        state_ef          = STATE_FACTORS.get(state, GRID_EF)
        acceleration      = 2.5  # default reasonable
        humidity, wind, pressure = 55.0, 10.0, 1013.0  # neutral defaults

        numeric_values = [
            engine_size, age_of_vehicle, mileage, speed, acceleration,
            temperature, humidity, wind, pressure,
            distance_km, fuel_used, elec_kwh,
            fuel_efficiency, adjusted_fuel, state_ef,
            NATIONAL_EE
        ]

        row = pd.DataFrame(
            [[vehicle_type, fuel_type, road_type, traffic_cond, state] + numeric_values],
            columns=CATEGORICAL_FEATS + NUMERIC_FEATS
        )

        prediction = float(model.predict(row)[0])
        prediction = max(0, round(prediction, 3))

        return jsonify({
            "success": True,
            "prediction": prediction,
            "unit": "kg CO2",
            "breakdown": {
                "fuel_used_liters": round(fuel_used, 2),
                "electricity_kwh": round(elec_kwh, 2),
                "state_emission_factor": round(state_ef, 4),
                "grid_emission_factor": round(GRID_EF, 4)
            }
        })

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 400


if __name__ == "__main__":
    app.run(debug=True, port=8000)
