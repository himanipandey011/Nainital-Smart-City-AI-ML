# routes/reports.py

import csv
import io
from flask import Blueprint, render_template, request, \
                  session, redirect, url_for, Response
from db.connection import get_connection

reports_bp = Blueprint('reports', __name__)

def is_logged_in():
    return 'user' in session

def is_authorized():
   return session.get('user', {}).get('Role') in ['Admin', 'Analyst' , 'Viewer']

# ── Main reports page ─────────────────────────────────────────────
@reports_bp.route('/reports')
def reports_page():
    if not is_logged_in():
        return redirect(url_for('login'))
    if not is_authorized():
        return redirect(url_for('dashboard'))

    from_date = request.args.get('from_date', '')
    to_date   = request.args.get('to_date',   '')

    conn   = get_connection()
    cursor = conn.cursor(dictionary=True)

    # ── Summary counts ──
    cursor.execute("SELECT COUNT(*) as c FROM Pollution_Data")
    pol_count = cursor.fetchone()['c']

    cursor.execute("SELECT COUNT(*) as c FROM Traffic_Data")
    trf_count = cursor.fetchone()['c']

    cursor.execute("SELECT COUNT(*) as c FROM Tourism_Data")
    tour_count = cursor.fetchone()['c']

    cursor.execute("SELECT COUNT(*) as c FROM Waste_Resource_Data")
    waste_count = cursor.fetchone()['c']

    # ── Pollution summary ──
    pol_query = "SELECT AVG(AQI) as avg_aqi, MAX(AQI) as max_aqi, MIN(AQI) as min_aqi, AVG(PM25) as avg_pm25, AVG(PM10) as avg_pm10 FROM Pollution_Data WHERE 1=1"
    pol_params = []
    if from_date:
        pol_query += " AND DateTime >= %s"
        pol_params.append(from_date)
    if to_date:
        pol_query += " AND DateTime <= %s"
        pol_params.append(to_date)
    cursor.execute(pol_query, pol_params)
    pol_summary = cursor.fetchone()

    # ── Traffic summary ──
    trf_query = "SELECT AVG(Vehicle_Count) as avg_vehicles, MAX(Vehicle_Count) as max_vehicles, AVG(Avg_Speed) as avg_speed, COUNT(CASE WHEN Congestion_Level='High' THEN 1 END) as high_congestion FROM Traffic_Data WHERE 1=1"
    trf_params = []
    if from_date:
        trf_query += " AND DateTime >= %s"
        trf_params.append(from_date)
    if to_date:
        trf_query += " AND DateTime <= %s"
        trf_params.append(to_date)
    cursor.execute(trf_query, trf_params)
    trf_summary = cursor.fetchone()

    # ── Tourism summary ──
    tour_query = "SELECT AVG(Tourists_Count) as avg_tourists, MAX(Tourists_Count) as max_tourists, AVG(Hotel_Occupancy) as avg_occupancy FROM Tourism_Data WHERE 1=1"
    tour_params = []
    if from_date:
        tour_query += " AND TimeStamp >= %s"
        tour_params.append(from_date)
    if to_date:
        tour_query += " AND TimeStamp <= %s"
        tour_params.append(to_date)
    cursor.execute(tour_query, tour_params)
    tour_summary = cursor.fetchone()

    # ── Waste summary ──
    waste_query = "SELECT SUM(Waste_Collected) as total_waste, SUM(Recycled_Waste) as total_recycled, AVG(Resource_Saved) as avg_saved FROM Waste_Resource_Data WHERE 1=1"
    waste_params = []
    if from_date:
        waste_query += " AND TimeStamp >= %s"
        waste_params.append(from_date)
    if to_date:
        waste_query += " AND TimeStamp <= %s"
        waste_params.append(to_date)
    cursor.execute(waste_query, waste_params)
    waste_summary = cursor.fetchone()

    # ── Chart data: AQI by location ──
    cursor.execute("""
        SELECT LocationID, ROUND(AVG(AQI),1) as avg_aqi
        FROM Pollution_Data
        GROUP BY LocationID
        ORDER BY LocationID
        LIMIT 10
    """)
    aqi_chart = cursor.fetchall()

    # ── Chart data: vehicles by location ──
    cursor.execute("""
        SELECT Location, ROUND(AVG(Vehicle_Count),0) as avg_vehicles
        FROM Traffic_Data
        GROUP BY Location
        ORDER BY avg_vehicles DESC
        LIMIT 10
    """)
    trf_chart = cursor.fetchall()

    # ── Chart data: tourists by area ──
    cursor.execute("""
        SELECT Area_Name, ROUND(AVG(Tourists_Count),0) as avg_tourists
        FROM Tourism_Data
        GROUP BY Area_Name
        ORDER BY avg_tourists DESC
        LIMIT 10
    """)
    tour_chart = cursor.fetchall()

    # ── Chart data: waste by area ──
    cursor.execute("""
        SELECT Area_Name,
               ROUND(SUM(Waste_Collected),1) as total_waste,
               ROUND(SUM(Recycled_Waste),1)  as total_recycled
        FROM Waste_Resource_Data
        GROUP BY Area_Name
        ORDER BY total_waste DESC
        LIMIT 10
    """)
    waste_chart = cursor.fetchall()

    # ── Recent data for tables ──
    cursor.execute(
        "SELECT * FROM Pollution_Data ORDER BY DateTime DESC LIMIT 8"
    )
    pol_table = cursor.fetchall()

    cursor.execute(
        "SELECT * FROM Traffic_Data ORDER BY DateTime DESC LIMIT 8"
    )
    trf_table = cursor.fetchall()

    cursor.execute(
        "SELECT * FROM Tourism_Data ORDER BY TimeStamp DESC LIMIT 8"
    )
    tour_table = cursor.fetchall()

    cursor.execute(
        "SELECT * FROM Waste_Resource_Data ORDER BY TimeStamp DESC LIMIT 8"
    )
    waste_table = cursor.fetchall()

    conn.close()

    def safe(val, decimals=1):
        if val is None:
            return 'N/A'
        return round(float(val), decimals)

    return render_template('reports.html',
        counts={
            'pollution': pol_count,
            'traffic':   trf_count,
            'tourism':   tour_count,
            'waste':     waste_count
        },
        pol_summary={
            'avg_aqi'  : safe(pol_summary['avg_aqi']),
            'max_aqi'  : safe(pol_summary['max_aqi']),
            'min_aqi'  : safe(pol_summary['min_aqi']),
            'avg_pm25' : safe(pol_summary['avg_pm25']),
            'avg_pm10' : safe(pol_summary['avg_pm10'])
        },
        trf_summary={
            'avg_vehicles'   : safe(trf_summary['avg_vehicles'], 0),
            'max_vehicles'   : safe(trf_summary['max_vehicles'], 0),
            'avg_speed'      : safe(trf_summary['avg_speed']),
            'high_congestion': trf_summary['high_congestion']
        },
        tour_summary={
            'avg_tourists' : safe(tour_summary['avg_tourists'], 0),
            'max_tourists' : safe(tour_summary['max_tourists'], 0),
            'avg_occupancy': safe(tour_summary['avg_occupancy'])
        },
        waste_summary={
            'total_waste'    : safe(waste_summary['total_waste']),
            'total_recycled' : safe(waste_summary['total_recycled']),
            'avg_saved'      : safe(waste_summary['avg_saved'])
        },
        aqi_labels    =[str(r['LocationID']) for r in aqi_chart],
        aqi_values    =[float(r['avg_aqi'])   for r in aqi_chart],
        trf_labels    =[r['Location']          for r in trf_chart],
        trf_values    =[float(r['avg_vehicles'])for r in trf_chart],
        tour_labels   =[r['Area_Name']         for r in tour_chart],
        tour_values   =[float(r['avg_tourists'])for r in tour_chart],
        waste_labels  =[r['Area_Name']         for r in waste_chart],
        waste_collected=[float(r['total_waste'])    for r in waste_chart],
        waste_recycled =[float(r['total_recycled']) for r in waste_chart],
        pol_table=pol_table,
        trf_table=trf_table,
        tour_table=tour_table,
        waste_table=waste_table,
        from_date=from_date,
        to_date=to_date
    )


# ── Export CSV routes ─────────────────────────────────────────────
@reports_bp.route('/reports/export/<data_type>')
def export_csv(data_type):
    if not is_logged_in() or not is_authorized():
        return redirect(url_for('login'))

    conn   = get_connection()
    cursor = conn.cursor(dictionary=True)

    if data_type == 'pollution':
        cursor.execute("SELECT * FROM Pollution_Data ORDER BY DateTime DESC")
        rows    = cursor.fetchall()
        headers = ['PollutionID','LocationID','PM25','PM10',
                   'CO_Level','NO2_Level','SO2_Level','AQI','DateTime']

    elif data_type == 'traffic':
        cursor.execute("SELECT * FROM Traffic_Data ORDER BY DateTime DESC")
        rows    = cursor.fetchall()
        headers = ['RouteID','Location','Vehicle_Count',
                   'Avg_Speed','Congestion_Level','DateTime']

    elif data_type == 'tourism':
        cursor.execute("SELECT * FROM Tourism_Data ORDER BY TimeStamp DESC")
        rows    = cursor.fetchall()
        headers = ['SpotID','Area_Name','Tourists_Count',
                   'Hotel_Occupancy','Month','TimeStamp']

    elif data_type == 'waste':
        cursor.execute(
            "SELECT * FROM Waste_Resource_Data ORDER BY TimeStamp DESC"
        )
        rows    = cursor.fetchall()
        headers = ['RecordID','Area_Name','Waste_Collected',
                   'Recycled_Waste','Resource_Used',
                   'Resource_Saved','Month','Year','TimeStamp']
    else:
        conn.close()
        return redirect(url_for('reports.reports_page'))

    conn.close()

    # Build CSV in memory
    output = io.StringIO()
    writer = csv.DictWriter(
        output, fieldnames=headers, extrasaction='ignore'
    )
    writer.writeheader()
    writer.writerows(rows)

    return Response(
        output.getvalue(),
        mimetype='text/csv',
        headers={
            'Content-Disposition':
                f'attachment; filename={data_type}_report.csv'
        }
    )