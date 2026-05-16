import mysql.connector

# Kendi bilgisayarımızdan Docker içindeki MySQL'e bağlanıyoruz
db_config = {
    "host": "127.0.0.1",
    "port": 3307,
    "user": "root",
    "password": "rootpassword",
    "database": "admin_panel"
}

def setup_advanced_db():
    try:
        conn = mysql.connector.connect(**db_config)
        cursor = conn.cursor()

        # 1. Denetim (Audit) Tablosu Oluşturma
        print("[*] 1. Audit Log (Denetim) tablosu olusturuluyor...")
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS audit_logs (
            id INT AUTO_INCREMENT PRIMARY KEY,
            action_name VARCHAR(100),
            affected_group_id INT,
            log_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)

        # 2. TRIGGER Oluşturma (Yeni ayar eklendiğinde otomatik tetiklenecek)
        print("[*] 2. Veritabani Trigger'i (Tetikleyici) ayarlaniyor...")
        cursor.execute("DROP TRIGGER IF EXISTS after_config_insert")
        cursor.execute("""
        CREATE TRIGGER after_config_insert
        AFTER INSERT ON group_configs
        FOR EACH ROW
        BEGIN
            INSERT INTO audit_logs (action_name, affected_group_id)
            VALUES ('YENI_GRUP_AYARI_EKLENDI', NEW.group_id);
        END
        """)

        # 3. STORED PROCEDURE Oluşturma (Eski logları temizleme motoru)
        print("[*] 3. Stored Procedure (Prosedur) ayarlaniyor...")
        cursor.execute("DROP PROCEDURE IF EXISTS clean_old_logs")
        cursor.execute("""
        CREATE PROCEDURE clean_old_logs()
        BEGIN
            DELETE FROM audit_logs WHERE log_time < NOW() - INTERVAL 30 DAY;
        END
        """)

        conn.commit()
        cursor.close()
        conn.close()
        print("\n[+] SAHANE! Madde 12 (Trigger ve Procedure) basariyla veritabanina islendi!")

    except Exception as e:
        print(f"\n[!] Bir hata olustu: {e}")

if __name__ == "__main__":
    setup_advanced_db()