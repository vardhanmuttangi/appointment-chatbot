import sqlite3
from datetime import datetime, timedelta

def init_db():
    conn = sqlite3.connect("appointments.db")
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            date TEXT,
            time TEXT,
            purpose TEXT,
            status TEXT DEFAULT 'available'
        )
    """)
    
    # Seed with available slots for the next 7 days
    slots = []
    base_date = datetime.today()
    times = ["09:00", "10:00", "11:00", "14:00", "15:00", "16:00"]
    
    for day_offset in range(1, 8):
        date = (base_date + timedelta(days=day_offset)).strftime("%Y-%m-%d")
        for time in times:
            slots.append((None, date, time, None, "available"))
    
    cursor.executemany("""
        INSERT OR IGNORE INTO appointments (name, date, time, purpose, status)
        VALUES (?, ?, ?, ?, ?)
    """, slots)
    
    conn.commit()
    conn.close()
    print("Database initialised with available slots")

if __name__ == "__main__":
    init_db()