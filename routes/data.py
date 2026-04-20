# routes/data.py

from flask import Blueprint, render_template, request, session, redirect, url_for
from db.connection import get_connection

data_bp = Blueprint('data', __name__)

# Helper to check login
def is_logged_in():
    return 'user' in session

# Main data page
@data_bp.route('/data')
def data_page():
    if not is_logged_in():
        return redirect(url_for('login'))
    if session['user']['Role'] == 'Viewer':
        return redirect(url_for('dashboard'))
    
    # Get active tab from query parameter if present
    active_tab = request.args.get('active_tab', 'pollution')
    message = request.args.get('message', '')
    error = request.args.get('error', '')

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM Pollution_Data ORDER BY DateTime DESC LIMIT 10"
    )
    pollution_data = cursor.fetchall()

    cursor.execute(
        "SELECT * FROM Traffic_Data ORDER BY DateTime DESC LIMIT 10"
    )
    traffic_data = cursor.fetchall()

    cursor.execute(
        "SELECT * FROM Tourism_Data ORDER BY TimeStamp DESC LIMIT 10"
    )
    tourism_data = cursor.fetchall()

    cursor.execute(
        "SELECT * FROM Waste_Resource_Data ORDER BY TimeStamp DESC LIMIT 10"
    )
    waste_data = cursor.fetchall()

    conn.close()

    return render_template('data.html',
        active_tab=active_tab,
        message=message,
        error=error,
        pollution_data=pollution_data,
        traffic_data=traffic_data,
        tourism_data=tourism_data,
        waste_data=waste_data
    )

# Add pollution record
@data_bp.route('/data/pollution', methods=['POST'])
def add_pollution():
    if not is_logged_in():
        return redirect(url_for('login'))
    if session['user']['Role'] == 'Viewer':
        return redirect(url_for('data.data_page',
                                error=str(e), active_tab='pollution'))

    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO Pollution_Data
            (LocationID, PM25, PM10, CO_Level, NO2_Level, SO2_Level, AQI, DateTime)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
        """, (
            request.form['location_id'],
            request.form['pm25'],
            request.form['pm10'],
            request.form['co_level'],
            request.form['no2_level'],
            request.form['so2_level'],
            request.form['aqi'],
            request.form['datetime']
        ))
        conn.commit()
        conn.close()
        return redirect(url_for('data.data_page', message='Pollution record added!'))
    except Exception as e:
        return redirect(url_for('data.data_page', error=str(e)))

# Add traffic record
@data_bp.route('/data/traffic', methods=['POST'])
def add_traffic():
    if not is_logged_in():
        return redirect(url_for('login'))
    if session['user']['Role'] == 'Viewer':
        return redirect(url_for('data.data_page',
                                error=str(e), active_tab='traffic'))

    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO Traffic_Data
            (Location, Vehicle_Count, Avg_Speed, Congestion_Level, DateTime)
            VALUES (%s,%s,%s,%s,%s)
        """, (
            request.form['location'],
            request.form['vehicle_count'],
            request.form['avg_speed'],
            request.form['congestion_level'],
            request.form['datetime']
        ))
        conn.commit()
        conn.close()
        return redirect(url_for('data.data_page', message='Traffic record added!'))
    except Exception as e:
        return redirect(url_for('data.data_page', error=str(e)))

# Add tourism record
@data_bp.route('/data/tourism', methods=['POST'])
def add_tourism():
    if not is_logged_in():
        return redirect(url_for('login'))
    if session['user']['Role'] == 'Viewer':
        return redirect(url_for('data.data_page',
                                error=str(e), active_tab='tourism'))

    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO Tourism_Data
            (Area_Name, Tourists_Count, Hotel_Occupancy, Month, TimeStamp)
            VALUES (%s,%s,%s,%s,%s)
        """, (
            request.form['area_name'],
            request.form['tourists_count'],
            request.form['hotel_occupancy'],
            request.form['month'],
            request.form['datetime']
        ))
        conn.commit()
        conn.close()
        return redirect(url_for('data.data_page', message='Tourism record added!'))
    except Exception as e:
        return redirect(url_for('data.data_page', error=str(e)))

# Add waste record
@data_bp.route('/data/waste', methods=['POST'])
def add_waste():
    if not is_logged_in():
        return redirect(url_for('login'))
    if session['user']['Role'] == 'Viewer':
        return redirect(url_for('data.data_page',
                                error=str(e), active_tab='waste'))

    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO Waste_Resource_Data
            (Area_Name, Waste_Collected, Recycled_Waste,
             Resource_Used, Resource_Saved, Month, Year, TimeStamp)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
        """, (
            request.form['area_name'],
            request.form['waste_collected'],
            request.form['recycled_waste'],
            request.form['resource_used'],
            request.form['resource_saved'],
            request.form['month'],
            request.form['year'],
            request.form['datetime']
        ))
        conn.commit()
        conn.close()
        return redirect(url_for('data.data_page', message='Waste record added!'))
    except Exception as e:
        return redirect(url_for('data.data_page', error=str(e)))

import pandas as pd
from flask import flash
import os

ALLOWED_EXTENSIONS = {'csv', 'txt'}

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def read_file(file):
    filename = file.filename
    if filename.endswith('.csv'):
        df = pd.read_csv(file)
    else:
        df = pd.read_csv(file, sep='\t')
    df.columns = df.columns.str.strip()
    return df

# Upload pollution CSV
@data_bp.route('/data/upload/pollution', methods=['POST'])
def upload_pollution():
    if not is_logged_in():
        return redirect(url_for('login'))

    file = request.files.get('file')
    if not file or not allowed_file(file.filename):
        return redirect(url_for('data.data_page', error='Please upload a valid CSV or TXT file'))

    try:
        df = read_file(file)
        conn = get_connection()
        cursor = conn.cursor()

        for _, row in df.iterrows():
            cursor.execute("""
                INSERT INTO Pollution_Data
                (LocationID, PM25, PM10, CO_Level,
                 NO2_Level, SO2_Level, AQI, DateTime)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
            """, (
                row['LocationID'], row['PM25'],
                row['PM10'],       row['CO_Level'],
                row['NO2_Level'],  row['SO2_Level'],
                row['AQI'],        row['DateTime']
            ))

        conn.commit()
        conn.close()

        # Prepare chart data
        pol_labels = df['LocationID'].astype(str).tolist()
        pol_aqi    = df['AQI'].fillna(0).tolist()
        pol_pm25   = df['PM25'].fillna(0).tolist()
        pol_pm10   = df['PM10'].fillna(0).tolist()

        # Reload all table data
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM Pollution_Data ORDER BY DateTime DESC LIMIT 10")
        pollution_data = cursor.fetchall()
        cursor.execute("SELECT * FROM Traffic_Data ORDER BY DateTime DESC LIMIT 10")
        traffic_data = cursor.fetchall()
        cursor.execute("SELECT * FROM Tourism_Data ORDER BY TimeStamp DESC LIMIT 10")
        tourism_data = cursor.fetchall()
        cursor.execute("SELECT * FROM Waste_Resource_Data ORDER BY TimeStamp DESC LIMIT 10")
        waste_data = cursor.fetchall()
        conn.close()

        return render_template('data.html',
            message=f'{len(df)} pollution records uploaded successfully!',
            active_tab='pollution',
            show_pol_chart=True,
            pol_labels=pol_labels,
            pol_aqi=pol_aqi,
            pol_pm25=pol_pm25,
            pol_pm10=pol_pm10,
            pollution_data=pollution_data,
            traffic_data=traffic_data,
            tourism_data=tourism_data,
            waste_data=waste_data
        )

    except Exception as e:
        return redirect(url_for('data.data_page',
               error=f'Upload failed: {str(e)}'))

# Upload traffic CSV
@data_bp.route('/data/upload/traffic', methods=['POST'])
def upload_traffic():
    if not is_logged_in():
        return redirect(url_for('login'))

    file = request.files.get('file')
    if not file or not allowed_file(file.filename):
        return redirect(url_for('data.data_page',
               error='Please upload a valid CSV or TXT file'))

    try:
        df = read_file(file)
        conn = get_connection()
        cursor = conn.cursor()

        for _, row in df.iterrows():
            cursor.execute("""
                INSERT INTO Traffic_Data
                (Location, Vehicle_Count, Avg_Speed,
                 Congestion_Level, DateTime)
                VALUES (%s,%s,%s,%s,%s)
            """, (
                row['Location'],       row['Vehicle_Count'],
                row['Avg_Speed'],      row['Congestion_Level'],
                row['DateTime']
            ))

        conn.commit()
        conn.close()

        trf_labels   = df['Location'].tolist()
        trf_vehicles = df['Vehicle_Count'].fillna(0).tolist()
        trf_speed    = df['Avg_Speed'].fillna(0).tolist()

        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM Pollution_Data ORDER BY DateTime DESC LIMIT 10")
        pollution_data = cursor.fetchall()
        cursor.execute("SELECT * FROM Traffic_Data ORDER BY DateTime DESC LIMIT 10")
        traffic_data = cursor.fetchall()
        cursor.execute("SELECT * FROM Tourism_Data ORDER BY TimeStamp DESC LIMIT 10")
        tourism_data = cursor.fetchall()
        cursor.execute("SELECT * FROM Waste_Resource_Data ORDER BY TimeStamp DESC LIMIT 10")
        waste_data = cursor.fetchall()
        conn.close()

        return render_template('data.html',
            message=f'{len(df)} traffic records uploaded successfully!',
            active_tab='traffic',
            show_trf_chart=True,
            trf_labels=trf_labels,
            trf_vehicles=trf_vehicles,
            trf_speed=trf_speed,
            pollution_data=pollution_data,
            traffic_data=traffic_data,
            tourism_data=tourism_data,
            waste_data=waste_data
        )

    except Exception as e:
        return redirect(url_for('data.data_page',
               error=f'Upload failed: {str(e)}'))

# Upload tourism CSV
@data_bp.route('/data/upload/tourism', methods=['POST'])
def upload_tourism():
    if not is_logged_in():
        return redirect(url_for('login'))

    file = request.files.get('file')
    if not file or not allowed_file(file.filename):
        return redirect(url_for('data.data_page',
               error='Please upload a valid CSV or TXT file'))

    try:
        df = read_file(file)
        conn = get_connection()
        cursor = conn.cursor()

        for _, row in df.iterrows():
            cursor.execute("""
                INSERT INTO Tourism_Data
                (Area_Name, Tourists_Count,
                 Hotel_Occupancy, Month, TimeStamp)
                VALUES (%s,%s,%s,%s,%s)
            """, (
                row['Area_Name'],      row['Tourists_Count'],
                row['Hotel_Occupancy'],row['Month'],
                row['TimeStamp']
            ))

        conn.commit()
        conn.close()

        tour_labels = df['Area_Name'].tolist()
        tour_count  = df['Tourists_Count'].fillna(0).tolist()
        tour_hotel  = df['Hotel_Occupancy'].fillna(0).tolist()

        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM Pollution_Data ORDER BY DateTime DESC LIMIT 10")
        pollution_data = cursor.fetchall()
        cursor.execute("SELECT * FROM Traffic_Data ORDER BY DateTime DESC LIMIT 10")
        traffic_data = cursor.fetchall()
        cursor.execute("SELECT * FROM Tourism_Data ORDER BY TimeStamp DESC LIMIT 10")
        tourism_data = cursor.fetchall()
        cursor.execute("SELECT * FROM Waste_Resource_Data ORDER BY TimeStamp DESC LIMIT 10")
        waste_data = cursor.fetchall()
        conn.close()

        return render_template('data.html',
            message=f'{len(df)} tourism records uploaded successfully!',
            active_tab='tourism',
            show_tour_chart=True,
            tour_labels=tour_labels,
            tour_count=tour_count,
            tour_hotel=tour_hotel,
            pollution_data=pollution_data,
            traffic_data=traffic_data,
            tourism_data=tourism_data,
            waste_data=waste_data
        )

    except Exception as e:
        return redirect(url_for('data.data_page',
               error=f'Upload failed: {str(e)}'))

# Upload waste CSV
@data_bp.route('/data/upload/waste', methods=['POST'])
def upload_waste():
    if not is_logged_in():
        return redirect(url_for('login'))

    file = request.files.get('file')
    if not file or not allowed_file(file.filename):
        return redirect(url_for('data.data_page',
               error='Please upload a valid CSV or TXT file'))

    try:
        df = read_file(file)
        conn = get_connection()
        cursor = conn.cursor()

        for _, row in df.iterrows():
            cursor.execute("""
                INSERT INTO Waste_Resource_Data
                (Area_Name, Waste_Collected, Recycled_Waste,
                 Resource_Used, Resource_Saved,
                 Month, Year, TimeStamp)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
            """, (
                row['Area_Name'],      row['Waste_Collected'],
                row['Recycled_Waste'], row['Resource_Used'],
                row['Resource_Saved'], row['Month'],
                row['Year'],           row['TimeStamp']
            ))

        conn.commit()
        conn.close()

        wst_labels    = df['Area_Name'].tolist()
        wst_collected = df['Waste_Collected'].fillna(0).tolist()
        wst_recycled  = df['Recycled_Waste'].fillna(0).tolist()
        wst_used      = df['Resource_Used'].fillna(0).tolist()
        wst_saved     = df['Resource_Saved'].fillna(0).tolist()

        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM Pollution_Data ORDER BY DateTime DESC LIMIT 10")
        pollution_data = cursor.fetchall()
        cursor.execute("SELECT * FROM Traffic_Data ORDER BY DateTime DESC LIMIT 10")
        traffic_data = cursor.fetchall()
        cursor.execute("SELECT * FROM Tourism_Data ORDER BY TimeStamp DESC LIMIT 10")
        tourism_data = cursor.fetchall()
        cursor.execute("SELECT * FROM Waste_Resource_Data ORDER BY TimeStamp DESC LIMIT 10")
        waste_data = cursor.fetchall()
        conn.close()

        return render_template('data.html',
            message=f'{len(df)} waste records uploaded successfully!',
            active_tab='waste',
            show_wst_chart=True,
            wst_labels=wst_labels,
            wst_collected=wst_collected,
            wst_recycled=wst_recycled,
            wst_used=wst_used,
            wst_saved=wst_saved,
            pollution_data=pollution_data,
            traffic_data=traffic_data,
            tourism_data=tourism_data,
            waste_data=waste_data
        )

    except Exception as e:
        return redirect(url_for('data.data_page',
               error=f'Upload failed: {str(e)}'))