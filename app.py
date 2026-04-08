# app.py

from flask import Flask, render_template, request, session, redirect, url_for
from db.connection import get_connection
import hashlib

app = Flask(__name__)
app.secret_key = 'nainital2024secret'

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

# Login page
@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = hash_password(request.form['password'])

        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT * FROM Users WHERE Username=%s AND PasswordHash=%s",
            (username, password)
        )
        user = cursor.fetchone()
        conn.close()

        if user:
            session['user'] = user
            return redirect(url_for('dashboard'))
        else:
            return render_template('login.html', error='Wrong username or password!')

    return render_template('login.html')

# Dashboard route
@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect(url_for('login'))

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

# Logout
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(debug=True)