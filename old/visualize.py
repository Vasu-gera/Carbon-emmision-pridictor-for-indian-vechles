import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
import os
import warnings

warnings.filterwarnings('ignore')

def generate_and_save_visuals(df):
    folder_name = 'visualization'
    if not os.path.exists(folder_name):
        os.makedirs(folder_name)

    sns.set(style="whitegrid")

    plt.figure(figsize=(10, 6))
    sns.histplot(df['CO2 Emissions(g/km)'], kde=True, color='red')
    plt.title('Distribution of CO2 Emissions')
    plt.savefig(f'{folder_name}/co2_distribution.png')
    plt.close()

    plt.figure(figsize=(10, 6))
    sns.scatterplot(x='Engine Size(L)', y='CO2 Emissions(g/km)', data=df)
    plt.title('Engine Size vs CO2 Emissions')
    plt.savefig(f'{folder_name}/engine_vs_co2.png')
    plt.close()

    plt.figure(figsize=(10, 6))
    sns.regplot(x='Fuel Consumption Comb (L/100 km)', y='CO2 Emissions(g/km)', 
                data=df, line_kws={"color":"red"})
    plt.title('Fuel Consumption vs CO2 Emissions')
    plt.savefig(f'{folder_name}/fuel_vs_co2.png')
    plt.close()

    plt.figure(figsize=(12, 8))
    numeric_df = df.select_dtypes(include=['float64', 'int64']) 
    sns.heatmap(numeric_df.corr(), annot=True, cmap='coolwarm', fmt='.2f')
    plt.title('Feature Correlation Heatmap')
    plt.savefig(f'{folder_name}/correlation_heatmap.png')
    plt.close()

if __name__ == "__main__":
    try:
        df = pd.read_csv('co2 Emissions.csv')
        df.drop_duplicates(inplace=True)
        generate_and_save_visuals(df)
    except Exception as e:
        print(f"Error: {e}")