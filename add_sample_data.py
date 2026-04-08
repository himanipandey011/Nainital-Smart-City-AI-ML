# add_sample_data.py
# Run once to add sample data for testing

import mysql.connector
from config import DB_CONFIG
from datetime import datetime, timedelta
import random

conn = mysql.connector.connect(**DB_CONFIG)
cursor = conn.cursor()

# Sample pollution data
locations = [101, 102, 103, 104, 105, 106, 107]
for i, loc in enumerate(locations):
    cursor.execute("""
        INSERT INTO Pollution_Data
        (LocationID, PM25, PM10, CO_Level, NO2_Level, SO2_Level, AQI, DateTime)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
    """, (
        loc,
        round(random.uniform(20, 80), 1),
        round(random.uniform(40, 120), 1),
        round(random.uniform(0.5, 2.0), 2),
        round(random.uniform(10, 60), 1),
        round(random.uniform(5, 30), 1),
        round(random.uniform(50, 250), 1),
        datetime.now() - timedelta(days=i)
    ))

# Sample traffic data
areas = ['Mall Road', 'Tallital', 'Mallital',
         'Naini Lake', 'Sher-Ka-Danda', 'Snow View', 'Bhowali']
for i, area in enumerate(areas):
    cursor.execute("""
        INSERT INTO Traffic_Data
        (Location, Vehicle_Count, Avg_Speed, Congestion_Level, DateTime)
        VALUES (%s,%s,%s,%s,%s)
    """, (
        area,
        random.randint(100, 800),
        round(random.uniform(10, 40), 1),
        random.choice(['Low', 'Medium', 'High']),
        datetime.now() - timedelta(days=i)
    ))

conn.commit()
conn.close()
print("✅ Sample data added successfully!")