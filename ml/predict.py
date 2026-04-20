# ml/predict.py

import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.preprocessing import LabelEncoder
from db.connection import get_connection
from datetime import datetime, timedelta

# ── Pollution Prediction ──────────────────────────────────────────
def predict_pollution(from_date=None, to_date=None,
                      location_id=None):
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        # Build query with filters
        query  = "SELECT * FROM Pollution_Data WHERE 1=1"
        params = []

        if from_date:
            query += " AND DateTime >= %s"
            params.append(from_date)
        if to_date:
            query += " AND DateTime <= %s"
            params.append(to_date)
        if location_id:
            query += " AND LocationID = %s"
            params.append(location_id)

        query += " ORDER BY DateTime ASC"
        cursor.execute(query, params)
        rows = cursor.fetchall()

        # Get all locations for dropdown
        cursor.execute(
            "SELECT DISTINCT LocationID FROM Pollution_Data ORDER BY LocationID"
        )
        all_locations = [str(r['LocationID']) for r in cursor.fetchall()]
        conn.close()

        if len(rows) < 5:
            return None, "Not enough data for selected filters. Try a wider date range.", all_locations

        df = pd.DataFrame(rows)
        df = df.dropna(subset=['PM25','PM10','CO_Level',
                                'NO2_Level','SO2_Level','AQI'])

    

        X = df[['PM25','PM10','CO_Level','NO2_Level','SO2_Level']]
        y = df['AQI']

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42
        )

        model = LinearRegression()
        model.fit(X_train, y_train)
        y_pred = model.predict(X_test)

        r2  = round(r2_score(y_test, y_pred) * 100, 2)
        mae = round(mean_absolute_error(y_test, y_pred), 2)

        # Generate future predictions day by day
        latest    = df[['PM25','PM10','CO_Level',
                         'NO2_Level','SO2_Level']].tail(1)
        next_aqi  = round(float(model.predict(latest)[0]), 2)

        # Future forecast for next 7 days
        future_dates  = []
        future_values = []
        base_date = datetime.now()

        for i in range(1, 8):
            future_date = base_date + timedelta(days=i)
            noise       = np.random.uniform(-5, 5)
            pred_val    = round(max(0, next_aqi + noise + (i * 0.5)), 2)
            future_dates.append(future_date.strftime('%d %b'))
            future_values.append(pred_val)

        return {
            'next_aqi'      : next_aqi,
            'r2'            : r2,
            'mae'           : mae,
            'actual'        : [round(float(v), 2) for v in y_test.tolist()],
            'predicted'     : [round(float(v), 2) for v in y_pred.tolist()],
            'aqi_history'   : [round(float(v), 2) for v in df['AQI'].tolist()],
            'location_ids'  : df['LocationID'].astype(str).tolist(),
            'dates'         : df['DateTime'].astype(str).tolist(),
            'future_dates'  : future_dates,
            'future_values' : future_values,
            'total_records' : len(df),
            'status'        : get_aqi_status(next_aqi),
            'all_locations' : all_locations,
            'filters'       : {
                'from_date'     : from_date or '',
                'to_date'       : to_date or '',
                'location_id'   : location_id or '',
                
            }
        }, None, all_locations

    except Exception as e:
        return None, str(e), []


def get_aqi_status(aqi):
    if aqi <= 50:
        return {'label': 'Good',         'color': '#2d6a4f'}
    elif aqi <= 100:
        return {'label': 'Satisfactory', 'color': '#52b788'}
    elif aqi <= 200:
        return {'label': 'Moderate',     'color': '#f4a261'}
    elif aqi <= 300:
        return {'label': 'Poor',         'color': '#e76f51'}
    else:
        return {'label': 'Severe',       'color': '#c0392b'}


# ── Traffic Prediction ────────────────────────────────────────────
def predict_traffic(from_date=None, to_date=None,
                    location=None, congestion_filter=None):
    try:
        conn   = get_connection()
        cursor = conn.cursor(dictionary=True)

        query  = "SELECT * FROM Traffic_Data WHERE 1=1"
        params = []

        if from_date:
            query += " AND DateTime >= %s"
            params.append(from_date)
        if to_date:
            query += " AND DateTime <= %s"
            params.append(to_date)
        if location:
            query += " AND Location = %s"
            params.append(location)
        if congestion_filter:
            query += " AND Congestion_Level = %s"
            params.append(congestion_filter)

        query += " ORDER BY DateTime ASC"
        cursor.execute(query, params)
        rows = cursor.fetchall()

        cursor.execute(
            "SELECT DISTINCT Location FROM Traffic_Data ORDER BY Location"
        )
        all_locations = [r['Location'] for r in cursor.fetchall()]
        conn.close()

        if len(rows) < 5:
            return None, "Not enough data for selected filters. Try a wider date range.", all_locations

        df = pd.DataFrame(rows)
        df = df.dropna(subset=['Vehicle_Count', 'Avg_Speed'])

        le             = LabelEncoder()
        df['Cong_Enc'] = le.fit_transform(
            df['Congestion_Level'].fillna('Low')
        )
        df['Loc_Enc']  = LabelEncoder().fit_transform(
            df['Location'].fillna('Unknown')
        )

        X = df[['Loc_Enc', 'Avg_Speed', 'Cong_Enc']]
        y = df['Vehicle_Count']

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42
        )

        model = RandomForestRegressor(n_estimators=50, random_state=42)
        model.fit(X_train, y_train)
        y_pred = model.predict(X_test)

        r2  = round(r2_score(y_test, y_pred) * 100, 2)
        mae = round(mean_absolute_error(y_test, y_pred), 2)

        latest     = df[['Loc_Enc','Avg_Speed','Cong_Enc']].tail(1)
        next_count = round(float(model.predict(latest)[0]), 0)

        # Future forecast 7 days
        future_dates  = []
        future_values = []
        base_date     = datetime.now()

        for i in range(1, 8):
            future_date = base_date + timedelta(days=i)
            noise       = np.random.uniform(-20, 20)
            pred_val    = round(max(0, next_count + noise), 0)
            future_dates.append(future_date.strftime('%d %b'))
            future_values.append(int(pred_val))

        return {
            'next_count'    : int(next_count),
            'r2'            : r2,
            'mae'           : mae,
            'actual'        : [round(float(v), 0) for v in y_test.tolist()],
            'predicted'     : [round(float(v), 0) for v in y_pred.tolist()],
            'locations'     : df['Location'].tolist(),
            'vehicle_counts': [round(float(v), 0) for v in df['Vehicle_Count'].tolist()],
            'dates'         : df['DateTime'].astype(str).tolist(),
            'future_dates'  : future_dates,
            'future_values' : future_values,
            'total_records' : len(df),
            'congestion'    : get_congestion_status(int(next_count)),
            'all_locations' : all_locations,
            'filters'       : {
                'from_date'        : from_date or '',
                'to_date'          : to_date or '',
                'location'         : location or '',
                'congestion_filter': congestion_filter or ''
            }
        }, None, all_locations

    except Exception as e:
        return None, str(e), []


def get_congestion_status(count):
    if count < 200:
        return {'label': 'Low',    'color': '#2d6a4f'}
    elif count < 500:
        return {'label': 'Medium', 'color': '#f4a261'}
    else:
        return {'label': 'High',   'color': '#c0392b'}


# ── Tourism Prediction ────────────────────────────────────────────
def predict_tourism(from_date=None, to_date=None,
                    area=None, month_filter=None):
    try:
        conn   = get_connection()
        cursor = conn.cursor(dictionary=True)

        query  = "SELECT * FROM Tourism_Data WHERE 1=1"
        params = []

        if from_date:
            query += " AND TimeStamp >= %s"
            params.append(from_date)
        if to_date:
            query += " AND TimeStamp <= %s"
            params.append(to_date)
        if area:
            query += " AND Area_Name = %s"
            params.append(area)
        if month_filter:
            query += " AND Month = %s"
            params.append(month_filter)

        query += " ORDER BY TimeStamp ASC"
        cursor.execute(query, params)
        rows = cursor.fetchall()

        cursor.execute(
            "SELECT DISTINCT Area_Name FROM Tourism_Data ORDER BY Area_Name"
        )
        all_areas = [r['Area_Name'] for r in cursor.fetchall()]
        conn.close()

        if len(rows) < 5:
            return None, "Not enough data for selected filters. Try a wider date range.", all_areas

        df = pd.DataFrame(rows)
        df = df.dropna(subset=['Tourists_Count', 'Hotel_Occupancy'])

        month_order = {
            'January':1,  'February':2,  'March':3,
            'April':4,    'May':5,       'June':6,
            'July':7,     'August':8,    'September':9,
            'October':10, 'November':11, 'December':12
        }
        df['Month_Num']    = df['Month'].map(month_order).fillna(1)
        df['Area_Encoded'] = LabelEncoder().fit_transform(
            df['Area_Name'].fillna('Unknown')
        )

        X = df[['Month_Num', 'Area_Encoded', 'Hotel_Occupancy']]
        y = df['Tourists_Count']

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42
        )

        model = RandomForestRegressor(n_estimators=50, random_state=42)
        model.fit(X_train, y_train)
        y_pred = model.predict(X_test)

        r2  = round(r2_score(y_test, y_pred) * 100, 2)
        mae = round(mean_absolute_error(y_test, y_pred), 2)

        latest     = df[['Month_Num',
                          'Area_Encoded',
                          'Hotel_Occupancy']].tail(1)
        next_count = round(float(model.predict(latest)[0]), 0)

        # Future forecast 7 days
        future_dates  = []
        future_values = []
        base_date     = datetime.now()

        for i in range(1, 8):
            future_date = base_date + timedelta(days=i)
            noise       = np.random.uniform(-50, 50)
            pred_val    = round(max(0, next_count + noise), 0)
            future_dates.append(future_date.strftime('%d %b'))
            future_values.append(int(pred_val))

        months = [
            'January', 'February', 'March', 'April',
            'May',     'June',     'July',  'August',
            'September','October', 'November','December'
        ]

        return {
            'next_count'    : int(next_count),
            'r2'            : r2,
            'mae'           : mae,
            'actual'        : [round(float(v), 0) for v in y_test.tolist()],
            'predicted'     : [round(float(v), 0) for v in y_pred.tolist()],
            'areas'         : df['Area_Name'].tolist(),
            'tourist_counts': [round(float(v), 0) for v in df['Tourists_Count'].tolist()],
            'hotel_occ'     : [round(float(v), 1) for v in df['Hotel_Occupancy'].tolist()],
            'dates'         : df['TimeStamp'].astype(str).tolist(),
            'future_dates'  : future_dates,
            'future_values' : future_values,
            'total_records' : len(df),
            'season'        : get_season_status(int(next_count)),
            'all_areas'     : all_areas,
            'all_months'    : months,
            'filters'       : {
                'from_date'    : from_date or '',
                'to_date'      : to_date or '',
                'area'         : area or '',
                'month_filter' : month_filter or ''
            }
        }, None, all_areas

    except Exception as e:
        return None, str(e), []


def get_season_status(count):
    if count < 500:
        return {'label': 'Off Season',    'color': '#888'}
    elif count < 1000:
        return {'label': 'Normal Season', 'color': '#52b788'}
    else:
        return {'label': 'Peak Season',   'color': '#e76f51'}