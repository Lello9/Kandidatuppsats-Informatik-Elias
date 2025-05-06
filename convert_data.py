import pandas as pd

# Steg 1: Läs in .pkl-filen
df = pd.read_pickle("my_data/695328.pkl")  # <-- se till att filen ligger i den här mappen

# Steg 2: Visa kolumner för att förstå innehållet
print("Kolumner i datan:", df.columns)

# Steg 3: Nollställ index och skapa tidssteg i sekunder
df = df.reset_index()
df['Time'] = (pd.to_datetime(df['timestamp']) - pd.to_datetime(df['timestamp'][0])).dt.total_seconds().astype(int)

# Steg 4: Skapa substationdata – konvertera kWh till W
df['substation1'] = df['kwh'] * 1000
df['substation2'] = 0
df['substation3'] = 0

# Steg 5: Exportera som heat_demands.csv med alla tre substationer
df[['Time', 'substation1', 'substation2', 'substation3']].to_csv(
    "examples/simple_system/data/input/heat_demands.csv",
    sep=';', index=False
)

print("✅ heat_demands.csv är skapad och sparad!")
