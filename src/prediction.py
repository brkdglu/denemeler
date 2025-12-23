import pandas as pd
import numpy as np
from pyignite import Client
import yaml
import os

from darts import TimeSeries
from darts.models import AutoCES
import uuid
from datetime import datetime
from pyignite import Client

def fetch_ignite_pyignite(host, port, query):

    ignite = Client()
    ignite.connect(host, port)

    rows = []
    with ignite.sql(query) as cursor:
        for row in cursor:
            rows.append(row)

    if rows:
        df = pd.DataFrame(rows)
    return df

if os.environ.get('TEST_MODE'):
    print("Running in TEST_MODE (Offline).")
    # Test modunda yerel CSV dosyasından oku
    # Docker run komutunda -v ile dosyayı /app/data/passenger.csv olarak mount etmelisiniz
    csv_path = '/app/data/passenger.csv'
    if os.path.exists(csv_path):
        print(f"Loading data from {csv_path}...")
        pax = pd.read_csv(csv_path)
        # Kolon isimlerini büyük harfe çevir (DB ile uyumluluk için)
        pax.columns = [c.upper() for c in pax.columns]
    else:
        raise FileNotFoundError(f"TEST_MODE aktif ama veri dosyası bulunamadı: {csv_path}")
else:
    query = """
    SELECT * FROM "Passenger".PASSENGER WHERE fromAirport = 'PTY'
    """

    pax = fetch_ignite_pyignite(host = "10.34.249.64",
                                port = 10800,
                                query = query)

date_cols = ['CHECKEDINAT', 'TDASPASSEDAT', 'BOARDEDAT']
pax[date_cols] = pax[date_cols].apply(pd.to_datetime, errors='coerce')

pax = pax[pax['BOARDEDAT'].notna()]
pax = pax[pax['FROMAIRPORT']=='PTY']

bias_table = pax[pax['FROMAIRPORT'] == 'PTY'].groupby('FLIGHTKEY').agg({
    'BOARDEDAT': lambda x: x.max() - x.min(),
    'FLIGHTKEY': 'size',
    'GATEWS' : lambda x: x.nunique()
}).rename(columns={'BOARDEDAT': 'Boarding_Duration', 'FLIGHTKEY': 'Passenger_Count', 'GATEWS': 'Unique_Gates'}).sort_values('Boarding_Duration', ascending=False).reset_index()

def remove_boarded_time_outliers(pax, minutes=60, min_group_size=2):

    df = pax.copy()
    if 'BOARDEDAT' not in df.columns:
        raise ValueError("DataFrame'de BOARDEDAT kolonu yok")
    # ensure datetime
    df['BOARDEDAT'] = pd.to_datetime(df['BOARDEDAT'], errors='coerce')

    def clean_group(g):
        if len(g) < min_group_size:
            return g  # küçük grupları olduğu gibi bırak
        g = g.sort_values('BOARDEDAT').copy()
        prev_diff = g['BOARDEDAT'].diff().dt.total_seconds().div(60)  # dakika
        next_diff = g['BOARDEDAT'].diff(-1).abs().dt.total_seconds().div(60)
        # Flag: önceki veya sonraki farkı eşiği aşıyorsa kaldır
        flagged = ((~prev_diff.isna()) & (prev_diff > minutes)) | ((~next_diff.isna()) & (next_diff > minutes))
        return g.loc[~flagged]

    cleaned = df.groupby('FLIGHTKEY', group_keys=False).apply(clean_group).reset_index(drop=True)
    return cleaned

pax = remove_boarded_time_outliers(pax, minutes=30, min_group_size=2)

df = pax[pax['BOARDEDAT'].notna()].copy().set_index('BOARDEDAT')

df = df.resample('15min').size().rename('pax_count').reset_index()

series = TimeSeries.from_dataframe(df, time_col='BOARDEDAT', value_cols='pax_count')

train, val = series[:-96*1], series[-96*1:]
season_length = 96  

ces = AutoCES(season_length=season_length)
ces.fit(train)
prediction_ces = ces.predict(len(val))

pred_df = prediction_ces.to_dataframe()
hourly_df = pred_df.resample('H').mean()

if os.environ.get('TEST_MODE'):
    print("\n--- TEST MODE RESULTS (No DB Insert) ---")
    print(hourly_df)
    print("----------------------------------------")
else:
    client = Client()
    client.connect("10.34.249.64", 10800)

    insert_query = """
    INSERT INTO PUBLIC.PAX_PREDICTIONS (ID, AIRPORT_IATA_CODE, FORECAST_TIMESTAMP, RESULTS, CREATE_TIME)
    VALUES (?, ?, ?, ?, ?)
    """

    create_time = datetime.now()
    inserted_count = 0

    for timestamp, row in hourly_df.iterrows():
        pax_value = int(row['pax_count']) 
        
        row_id = uuid.uuid4()
        
        try:
            client.sql(insert_query, query_args=[
                row_id,
                'PTY',
                timestamp,
                pax_value,
                create_time
            ])
            inserted_count += 1
        except Exception as e:
            print(f"Error inserting row for {timestamp}: {e}")

    client.close()
    print(f"Inserted {inserted_count} hourly predictions into PUBLIC.PAX_PREDICTIONS.")