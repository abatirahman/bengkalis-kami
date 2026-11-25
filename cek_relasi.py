"""cek_relasi.py - Menampilkan relasi (foreign key) database MySQL Bengkalis_Kami."""
import mysql.connector

DB_CONFIG = {
    "host": "127.0.0.1",
    "user": "root",
    "password": "root",
    "database": "Bengkalis_Kami",
}

try:
    conn = mysql.connector.connect(**DB_CONFIG)
except mysql.connector.Error as e:
    raise SystemExit(f"Gagal terhubung ke MySQL Bengkalis_Kami: {e}")

cur = conn.cursor(dictionary=True)

# Ambil daftar tabel dari database
cur.execute(
    "SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES "
    "WHERE TABLE_SCHEMA = %s AND TABLE_TYPE = 'BASE TABLE'",
    (DB_CONFIG["database"],),
)
tabel = [r["TABLE_NAME"] for r in cur.fetchall()]

for t in tabel:
    print(f"\n[{t}]")
    # Ambil foreign key dari INFORMATION_SCHEMA
    cur.execute(
        """SELECT kcu.COLUMN_NAME, kcu.REFERENCED_TABLE_NAME,
                  kcu.REFERENCED_COLUMN_NAME, rc.DELETE_RULE
           FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE kcu
           JOIN INFORMATION_SCHEMA.REFERENTIAL_CONSTRAINTS rc
             ON kcu.CONSTRAINT_NAME = rc.CONSTRAINT_NAME
            AND kcu.TABLE_SCHEMA = rc.CONSTRAINT_SCHEMA
          WHERE kcu.TABLE_SCHEMA = %s AND kcu.TABLE_NAME = %s
            AND kcu.REFERENCED_TABLE_NAME IS NOT NULL""",
        (DB_CONFIG["database"], t),
    )

    fk = cur.fetchall()
    if not fk:
        print("  (tabel induk, tidak punya foreign key)")
    for r in fk:
        print(f"  {r['COLUMN_NAME']} -> {r['REFERENCED_TABLE_NAME']}({r['REFERENCED_COLUMN_NAME']})  ON DELETE {r['DELETE_RULE']}")
    cur.execute(f"SELECT COUNT(*) AS cnt FROM `{t}`")
    print(f"  jumlah baris: {cur.fetchone()['cnt']}")

cur.close()
conn.close()
print("\nSelesai.")
