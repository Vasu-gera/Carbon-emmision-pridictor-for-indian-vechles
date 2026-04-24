# EcoPredict | Carbon Decision Support for Indian Mobility

EcoPredict is an advanced machine learning platform designed to predict CO2 emissions for vehicles operating in India. Powered by an optimized XGBoost engine and featuring a premium, responsive "Deep Night" Glassmorphism UI, this application provides high-fidelity, scientifically validated emission estimates.

## 📖 Project Background & Datasets

### The Canadian Origin Story (Archived in `old/`)
When we initially started the project, we faced a lack of structured data for Indian vehicles. Our first iterations and models were developed using a Canadian government fuel consumption dataset. *(You can find the scripts and assets from this phase in the `old` folder).* This initial step helped us build out our data pipeline and test different regression models before fully committing to the system architecture.

### The Shift to Indian Data (Current)
Once we successfully acquired a reliable `vehicle_emission_dataset.csv` that reflected the Indian automotive ecosystem, we shifted our focus entirely. Our current model uses this Indian dataset, achieving an exceptional **99.98% R² accuracy**. It also leverages additional grid emission factors and state-level benchmarking inspired by data portals like NITI Aayog.

## 🛠️ Tech Stack
* **Backend:** Python 3, Flask, Pandas, NumPy, scikit-learn / XGBoost
* **Frontend:** HTML5, CSS3 (Custom Glassmorphism UI), Vanilla JavaScript
* **Data Visualization:** Chart.js

## 📊 Model Performance Metrics
Since predicting CO2 emissions is a **Regression** task (predicting a continuous value in kg) rather than a classification task, we use regression metrics instead of an F1-Score. Our final optimized XGBoost model achieves the following metrics on the Indian automotive testing set:
* **Winning Model:** XGBoost (`n_estimators: 200`, `max_depth: 6`, `learning_rate: 0.1`)
* **R² Score:** 0.9998 *(99.98% variance explained)*
* **Mean Absolute Error (MAE):** 0.2029 kg CO2
* **Root Mean Squared Error (RMSE):** 0.3247 kg CO2 

## ✨ Key Features
* **Carbon Configurator:** Input vehicle type, fuel source, primary environment, and congestion levels.
* **Geographical Vectoring:** Refines predictions based on state-specific grid emission factors across India.
* **Premium UX/UI:** Highly responsive "Deep Night" theme fully optimized for both desktop and mobile devices.
* **Smart Dashboards:** Grade ratings and interactive Chart.js widgets comparing your vehicle to the national average.
* **Local Persistence:** Saves prediction history directly in your browser's local storage—no database required.

## 🚀 Installation & Local Setup

1. **Clone the repository** (or download the source code).

2. **Navigate to the project directory:**
   ```bash
   cd CO2-Emission-Prediction-main
   ```

3. **Install dependencies:**
   Ensure you have Python installed, then install the required packages using the `requirements.txt`:
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the application:**
   ```bash
   python app.py
   ```

5. **Access the platform:**
   Open your web browser and navigate to `http://127.0.0.1:8000` (or `http://localhost:8000`).

## 🌐 Deploy on Render

This project is set up to run on Render as a Python web service.

1. **Push the repo to GitHub** if it is not already there.
2. **Log in to Render** and click **New +** → **Web Service**.
3. **Connect this GitHub repository**.
4. Render should detect the configuration in [render.yaml](render.yaml).
5. Deploy the service.

The app starts with `gunicorn app:app`, and the trained model is loaded from the repository root, so your own model file works as long as these files stay committed:
* `best_indian_co2_model.sav`
* `model_metadata.json`

If you replace the model later, commit the new `.sav` file and matching metadata file, then redeploy on Render.

## 📂 Repository Structure
* `app.py` - Main Flask application handling API routing and model inference.
* `train_indian_model.py` - Script used to train the XGBoost model on the Indian dataset.
* `best_indian_co2_model.sav` - The serialized, production-ready machine learning model.
* `model_metadata.json` & `model_metrics.txt` - Model characteristics and evaluation performance.
* `vehicle_emission_dataset.csv` - The core dataset for Indian vehicles.
* `templates/` - Contains the `index.html` file for the frontend UI.
* `static/` - Contains the styling (`style.css`), logic (`script.js`), and UI assets (`logo_premium.png`, `hero_premium.png`, `banner.png`).
* `old/` - Contains the earlier iteration of the project built on the Canadian dataset.

## 👥 The Team
**2nd Year Mini Project**
* **Vasu Gera** (24BCS10027)
* **Rishti** (24BCS10034)
* **Simran** (24BCS10767)
* **Abhishek Mishra** (24BCS12329)
