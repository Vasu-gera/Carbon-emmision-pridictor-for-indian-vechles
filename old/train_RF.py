import pandas as pd
import warnings
import joblib
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_squared_error, r2_score

warnings.filterwarnings('ignore')

def train_rf():
    df = pd.read_csv('co2 Emissions.csv')
    df.drop_duplicates(inplace=True)
    df.reset_index(drop=True, inplace=True)

    features = ['Engine Size(L)', 'Cylinders', 'Fuel Consumption Comb (L/100 km)']
    X = df[features]
    y = df['CO2 Emissions(g/km)']
    
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    model = RandomForestRegressor(n_estimators=100, random_state=42)
    model.fit(X_train, y_train)
    
    preds = model.predict(X_test)
    r2 = r2_score(y_test, preds)
    mse = mean_squared_error(y_test, preds)
    
    joblib.dump(model, 'random_forest_model.sav')
    
    with open('model_metrics.txt', 'a') as f:
        f.write("\nRANDOM FOREST REGRESSOR RESULTS\n")
        f.write(f"R2 Score: {r2:.4f}\n")
        f.write(f"MSE: {mse:.4f}\n")
        f.write("-" * 30 + "\n")
    
    print("Random Forest trained. Metrics added to model_metrics.txt")

if __name__ == "__main__":
    train_rf()