import pandas as pd
import warnings
import joblib
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_squared_error, r2_score

warnings.filterwarnings('ignore')

def load_and_clean_data(filepath):
    df = pd.read_csv(filepath)
    df.drop_duplicates(inplace=True)
    df.reset_index(drop=True, inplace=True)
    return df

def train_and_save_model(df):
    features = ['Engine Size(L)', 'Cylinders', 'Fuel Consumption Comb (L/100 km)']
    X = df[features]
    y = df['CO2 Emissions(g/km)']
    
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    model = LinearRegression()
    model.fit(X_train, y_train)
    
    predictions = model.predict(X_test)
    r2 = r2_score(y_test, predictions)
    mse = mean_squared_error(y_test, predictions)
    
    print(f"R2 Score: {r2}")
    
    joblib.dump(model, 'co2_model.sav')
    
    with open('model_metrics.txt', 'w') as f:
        f.write("Model Performance Metrics\n")
        f.write("=========================\n")
        f.write(f"R2 Score: {r2:.4f}\n")
        f.write(f"Mean Squared Error: {mse:.4f}\n")
        f.write("\nFeatures used:\n")
        for feature in features:
            f.write(f"- {feature}\n")
            
    return model

if __name__ == "__main__":
    data = load_and_clean_data('co2 Emissions.csv')
    train_and_save_model(data)