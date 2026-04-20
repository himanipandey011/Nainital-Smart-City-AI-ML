# routes/users.py

import hashlib
from flask import Blueprint, render_template, request, \
                  session, redirect, url_for
from db.connection import get_connection

users_bp = Blueprint('users', __name__)

def is_logged_in():
    return 'user' in session

def is_admin():
    return session.get('user', {}).get('Role') == 'Admin'

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

# ── Main users page ───────────────────────────────────────────────
@users_bp.route('/users')
def users_page():
    if not is_logged_in():
        return redirect(url_for('login'))
    if not is_admin():
        return redirect(url_for('dashboard'))

    message = request.args.get('message', '')
    error   = request.args.get('error',   '')

    conn   = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM Users ORDER BY UserID ASC")
    users = cursor.fetchall()
    conn.close()

    return render_template('users.html',
        users=users,
        message=message,
        error=error
    )

# ── Add new user ──────────────────────────────────────────────────
@users_bp.route('/users/add', methods=['POST'])
def add_user():
    if not is_logged_in() or not is_admin():
        return redirect(url_for('login'))

    name     = request.form.get('name',     '').strip()
    username = request.form.get('username', '').strip()
    password = request.form.get('password', '').strip()
    role     = request.form.get('role',     'Viewer')

    if not name or not username or not password:
        return redirect(url_for('users.users_page',
               error='All fields are required.'))

    try:
        conn   = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO Users (Name, Role, Username, PasswordHash)
            VALUES (%s, %s, %s, %s)
        """, (name, role, username, hash_password(password)))
        conn.commit()
        conn.close()
        return redirect(url_for('users.users_page',
               message=f'User {name} added successfully!'))
    except Exception as e:
        if '1062' in str(e):
            return redirect(url_for('users.users_page',
                   error=f'Username "{username}" already exists.'))
        return redirect(url_for('users.users_page',
               error=str(e)))

# ── Edit user role ────────────────────────────────────────────────
@users_bp.route('/users/edit/<int:user_id>', methods=['POST'])
def edit_user(user_id):
    if not is_logged_in() or not is_admin():
        return redirect(url_for('login'))

    # Prevent admin from changing their own role
    if session['user']['UserID'] == user_id:
        return redirect(url_for('users.users_page',
               error='You cannot edit your own role.'))

    new_role = request.form.get('role', 'Viewer')
    new_name = request.form.get('name', '').strip()

    try:
        conn   = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE Users SET Role = %s, Name = %s
            WHERE UserID = %s
        """, (new_role, new_name, user_id))
        conn.commit()
        conn.close()
        return redirect(url_for('users.users_page',
               message='User updated successfully!'))
    except Exception as e:
        return redirect(url_for('users.users_page',
               error=str(e)))

# ── Reset password ────────────────────────────────────────────────
@users_bp.route('/users/reset/<int:user_id>', methods=['POST'])
def reset_password(user_id):
    if not is_logged_in() or not is_admin():
        return redirect(url_for('login'))

    new_password = request.form.get('new_password', '').strip()

    if not new_password:
        return redirect(url_for('users.users_page',
               error='Password cannot be empty.'))

    if len(new_password) < 6:
        return redirect(url_for('users.users_page',
               error='Password must be at least 6 characters.'))

    try:
        conn   = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE Users SET PasswordHash = %s
            WHERE UserID = %s
        """, (hash_password(new_password), user_id))
        conn.commit()
        conn.close()
        return redirect(url_for('users.users_page',
               message='Password reset successfully!'))
    except Exception as e:
        return redirect(url_for('users.users_page',
               error=str(e)))

# ── Delete user ───────────────────────────────────────────────────
@users_bp.route('/users/delete/<int:user_id>', methods=['POST'])
def delete_user(user_id):
    if not is_logged_in() or not is_admin():
        return redirect(url_for('login'))

    # Prevent admin from deleting themselves
    if session['user']['UserID'] == user_id:
        return redirect(url_for('users.users_page',
               error='You cannot delete your own account.'))

    try:
        conn   = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "DELETE FROM Users WHERE UserID = %s", (user_id,)
        )
        conn.commit()
        conn.close()
        return redirect(url_for('users.users_page',
               message='User deleted successfully!'))
    except Exception as e:
        return redirect(url_for('users.users_page',
               error=str(e)))