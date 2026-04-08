# create_admin.py
# Run this ONE TIME only to create admin logins

import mysql.connector
import hashlib
from config import DB_CONFIG

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

# Add your two admin users here
admins = [
    {
        "name": "Manju Durgapal",
        "role": "Admin",
        "username": "manju",
        "password": "manju123"
    },
    {
        "name": "Himani Pandey",  
        "role": "Admin",
        "username": "admin",
        "password": "admin123"    
    }
]

try:
    conn = mysql.connector.connect(**DB_CONFIG)
    cursor = conn.cursor()

    for admin in admins:
        cursor.execute(
            "INSERT INTO Users (Name, Role, Username, PasswordHash) VALUES (%s, %s, %s, %s)",
            (
                admin["name"],
                admin["role"],
                admin["username"],
                hash_password(admin["password"])
            )
        )
        print(f"✅ Created: {admin['name']} | Username: {admin['username']} | Password: {admin['password']}")

    conn.commit()
    conn.close()
    print("\n✅ All admin users created successfully!")

except Exception as e:
    print("❌ Error:", e)