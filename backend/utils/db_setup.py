import sqlite3
import os

# 📁 المسار الآمن لقاعدة البيانات
DB_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "../db/hrbuddy.db"))

# 🗂️ تأكد من وجود مجلد القاعدة
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

# 🔗 افتح اتصال بقاعدة البيانات
conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

# 🧱 إنشاء جدول الوظائف
cur.execute("""
CREATE TABLE IF NOT EXISTS jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT NOT NULL
)
""")

# 🧱 إنشاء جدول المرشحين الجديد
cur.execute("""
CREATE TABLE IF NOT EXISTS candidates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    email TEXT NOT NULL,
    filename TEXT NOT NULL,
    filepath TEXT NOT NULL,
    score REAL,
    resume_text TEXT,
    FOREIGN KEY (job_id) REFERENCES jobs(id)
)
""")

# 💾 حفظ وإغلاق الاتصال
conn.commit()
conn.close()

print("✅ Database and all tables created successfully!")
