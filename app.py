# app.py

from flask import Flask, render_template, request, session, redirect, url_for
from db.connection import get_connection
from routes.data import data_bp
from routes.reports import reports_bp
from routes.users import users_bp
from ml.predict import predict_pollution, predict_traffic, predict_tourism
import hashlib

app = Flask(__name__)
app.secret_key = 'nainital2024secret'

app.register_blueprint(data_bp)
app.register_blueprint(reports_bp)
app.register_blueprint(users_bp)

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

# Login page
# @app.route('/', methods=['GET', 'POST'])
# def login():
#     if request.method == 'POST':
#         username = request.form.get('username', '').strip()
#         password = hash_password(request.form['password'])

#         conn = get_connection()
#         cursor = conn.cursor(dictionary=True)
#         cursor.execute(
#             "SELECT * FROM Users WHERE Username=%s AND PasswordHash=%s",
#             (username, password)
#         )
#         user = cursor.fetchone()
#         conn.close()

#         if user:
#             session['user'] = user
#             return redirect(url_for('dashboard'))
#         else:
#             return render_template('login.html', error='Wrong username or password!')

#     return render_template('login.html')

@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        form_type = request.form.get('form_type', 'login')

        # ── Handle Login ──
        if form_type == 'login':
            username = request.form.get('username', '').strip()
            password = request.form.get('password', '').strip()

            if not username or not password:
                return render_template('login.html',
                    error='Please enter username and password.')

            conn   = get_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute(
                "SELECT * FROM Users WHERE Username=%s AND PasswordHash=%s",
                (username, hash_password(password))
            )
            user = cursor.fetchone()
            conn.close()

            if user:
                session['user'] = user
                if user['Role'] == 'Viewer':
                    return redirect(url_for('reports.reports_page'))
                return redirect(url_for('dashboard'))
            else:
                return render_template('login.html',
                    error='Wrong username or password!')

        # ── Handle Register ──
        elif form_type == 'register':
            name     = request.form.get('reg_name',     '').strip()
            username = request.form.get('reg_username', '').strip()
            password = request.form.get('reg_password', '').strip()
            confirm  = request.form.get('reg_confirm',  '').strip()

            if not name or not username or not password:
                return render_template('login.html',
                    error='All fields are required.',
                    show_register=True)

            if len(password) < 6:
                return render_template('login.html',
                    error='Password must be at least 6 characters.',
                    show_register=True)

            if password != confirm:
                return render_template('login.html',
                    error='Passwords do not match.',
                    show_register=True)

            try:
                conn   = get_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO Users
                    (Name, Role, Username, PasswordHash)
                    VALUES (%s, %s, %s, %s)
                """, (
                    name,
                    'Viewer',
                    username,
                    hash_password(password)
                ))
                conn.commit()
                conn.close()

                return render_template('login.html',
                    success=f'Account created successfully! Please login as {username}.',
                    show_register=False)

            except Exception as e:
                if '1062' in str(e):
                    return render_template('login.html',
                        error=f'Username "{username}" is already taken.',
                        show_register=True)
                return render_template('login.html',
                    error=str(e),
                    show_register=True)

    return render_template('login.html')

# Dashboard route
@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect(url_for('login'))
    if session['user']['Role'] == 'Viewer':
        return redirect(url_for('reports.reports_page'))

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    # Get counts for summary cards
    cursor.execute("SELECT COUNT(*) as count FROM Pollution_Data")
    pollution_count = cursor.fetchone()['count']

    cursor.execute("SELECT COUNT(*) as count FROM Traffic_Data")
    traffic_count = cursor.fetchone()['count']

    cursor.execute("SELECT COUNT(*) as count FROM Tourism_Data")
    tourism_count = cursor.fetchone()['count']

    cursor.execute("SELECT COUNT(*) as count FROM Waste_Resource_Data")
    waste_count = cursor.fetchone()['count']

    # Get recent pollution data for table
    cursor.execute(
        "SELECT * FROM Pollution_Data ORDER BY DateTime DESC LIMIT 5"
    )
    pollution_data = cursor.fetchall()

    # Get pollution chart data
    cursor.execute(
        "SELECT LocationID, AQI FROM Pollution_Data ORDER BY DateTime DESC LIMIT 7"
    )
    pollution_chart = cursor.fetchall()

    # Get traffic chart data
    cursor.execute(
        "SELECT Location, Vehicle_Count FROM Traffic_Data ORDER BY DateTime DESC LIMIT 7"
    )
    traffic_chart = cursor.fetchall()

    conn.close()

    return render_template(
        'dashboard.html',
        counts={
            'pollution': pollution_count,
            'traffic':   traffic_count,
            'tourism':   tourism_count,
            'waste':     waste_count
        },
        pollution_data=pollution_data,
        pollution_labels=[str(r['LocationID']) for r in pollution_chart],
        pollution_values=[r['AQI'] or 0 for r in pollution_chart],
        traffic_labels=[r['Location'] or 'N/A' for r in traffic_chart],
        traffic_values=[r['Vehicle_Count'] or 0 for r in traffic_chart]
    )

@app.route('/predictions', methods=['GET', 'POST'])
def predictions():
    if 'user' not in session:
        return redirect(url_for('login'))
    # only Admin and Analyst
    if session['user']['Role'] == 'Viewer':
        return redirect(url_for('dashboard'))

    # ── Pollution filters ──
    pol_from     = request.form.get('pol_from', '')
    pol_to       = request.form.get('pol_to', '')
    pol_loc      = request.form.get('pol_location', '')
    #pol_aqi_thr  = request.form.get('pol_aqi_threshold', '')

    # ── Traffic filters ──
    trf_from     = request.form.get('trf_from', '')
    trf_to       = request.form.get('trf_to', '')
    trf_loc      = request.form.get('trf_location', '')
    trf_cong     = request.form.get('trf_congestion', '')

    # ── Tourism filters ──
    tour_from    = request.form.get('tour_from', '')
    tour_to      = request.form.get('tour_to', '')
    tour_area    = request.form.get('tour_area', '')
    tour_month   = request.form.get('tour_month', '')

    # Run predictions with filters
    pol,  pol_error,  pol_locs  = predict_pollution(
        pol_from or None,
        pol_to   or None,
        pol_loc  or None,
        
    )
    trf,  trf_error,  trf_locs  = predict_traffic(
        trf_from or None,
        trf_to   or None,
        trf_loc  or None,
        trf_cong or None
    )
    tour, tour_error, tour_areas = predict_tourism(
        tour_from  or None,
        tour_to    or None,
        tour_area  or None,
        tour_month or None
    )

    # Get active tab from form
    active_tab = request.form.get('active_tab', 'pollution')

    return render_template('predictions.html',
        pol=pol,   pol_error=pol_error,   pol_locs=pol_locs,
        trf=trf,   trf_error=trf_error,   trf_locs=trf_locs,
        tour=tour, tour_error=tour_error, tour_areas=tour_areas,
        active_tab=active_tab
    )
# Logout
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(debug=True)