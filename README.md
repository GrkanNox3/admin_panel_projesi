# 🚀 Full-Stack Dinamik Admin Paneli ve RAG Yapay Zeka Sistemi

**Öğrenciler:**
* GÜRKAN PATLAR 90240000257
* İBRAHİM DİNÇ 90240000535
* HAMZA AKÇİÇEK 90240000225

Bu proje, modern web teknolojileri ve mikroservis mimarisi kullanılarak geliştirilmiş, gelişmiş yetki yönetimine ve entegre yapay zeka (RAG) özelliklerine sahip bir yönetim panelidir.

## 🛠️ Kullanılan Teknolojiler
* **Backend:** Python, FastAPI (Microservice Mimarisi)
* **Frontend:** HTML5, Vanilla JavaScript, TailwindCSS, GrapesJS
* **Veritabanı & Önbellek:** MySQL (JSON Data & Triggers), Redis
* **Message Broker:** RabbitMQ (RPC Pattern)
* **Konteynerizasyon:** Docker & Docker Compose

## 🌟 Temel Özellikler (Proje İsterleri %100 Karşılanmıştır)
1. **Dinamik Yetkilendirme:** Supervisor, diğer grupların (Öğrenci, Okul, İşletme) sayfa, dosya yükleme (txt, pdf, docx vb.) ve CRUD yetkilerini arayüzden anlık olarak belirler.
2. **JSON Tabanlı Yapılandırma:** Yetkiler MySQL üzerinde JSON formatında tutulur ve performans için **Redis** üzerinde önbelleklenir.
3. **RabbitMQ RPC Loglama:** Sistemdeki işlemler (dosya yükleme, AI sohbeti, yetki güncelleme) RabbitMQ üzerinden asenkron olarak işçiye (consumer) iletilir. RPC mimarisi sayesinde arayüze anında başarılı/zaman aşımı geri bildirimi döner.
4. **RAG Destekli YZ Asistanı:** Sistemin sağ alt köşesinde yüzen bir RAG Yapay Zeka paneli bulunur. Sorulan soruları, veritabanındaki sistem bağlamını (context) okuyarak cevaplar.
5. **Yapay Zeka ile Dosya Analizi:** 
   * `.docx` dosyaları YZ tarafından okunup GrapesJS üzerinde düzenlenebilir HTML'e dönüştürülür.
   * `.txt` dosyalarındaki promptlar RAG mimarisiyle analiz edilerek raporlanır.

---

## ⚙️ Proje Kurulum ve Çalıştırma Adımları

Projeyi sorunsuz bir şekilde çalıştırmak için bilgisayarınızda **Docker** ve **Docker Compose** kurulu olmalıdır.

### 1. Veritabanının (MySQL) Oluşturulması ve SQL Dosyasının Yüklenmesi
Projenin veritabanı Docker üzerinde izole bir konteyner olarak çalışmaktadır. Veritabanını başlatmak ve örnek verileri (`ornek_veritabani.sql`) içeri aktarmak için terminalde aşağıdaki komutları sırasıyla çalıştırın:

Önce veritabanı konteynerini başlatın:
```bash
docker-compose up -d mysql
```
Veritabanı ayağa kalktıktan sonra, proje dizininde bulunan `ornek_veritabani.sql` yedeğini MySQL'e yüklemek için şu komutu çalıştırın:
```bash
docker exec -i proje_mysql mysql -uroot -prootpassword admin_panel < ornek_veritabani.sql
```

### 2. Backend Servisinin Oluşturulması ve Ayağa Kaldırılması
Backend (FastAPI) ve asenkron loglama yapan RabbitMQ Consumer servisimiz kendi Dockerfile dosyaları üzerinden derlenmektedir. Tüm mimariyi tek seferde inşa edip ayağa kaldırmak için terminalde şu komutu çalıştırın:
```bash
docker-compose up --build -d
```
*(Bu komut api servisini 8000 portunda, consumer servisini ise arka planda çalıştıracaktır.)*

### 3. Frontend Servisinin Oluşturulması ve Ayağa Kaldırılması
Projenin önyüzü HTML ve Vanilla JS ile geliştirilmiştir. Arayüzü ayağa kaldırmak için proje dizininde basit bir lokal sunucu başlatmak yeterlidir. VS Code üzerinden `login.html` dosyasına sağ tıklayıp **"Open with Live Server"** seçeneğini kullanabilirsiniz.

Alternatif olarak terminalden Python ile basit bir frontend sunucusu başlatmak için:
```bash
python -m http.server 5500
```

### 4. Projenin URL Adresi ve Test İşlemleri
Sistem ayağa kalktıktan sonra tarayıcınızdan projeyi test edebilirsiniz:

* **Frontend (Kullanıcı Arayüzü) Erişim Adresi:** `http://localhost:5500/login.html`
* **Backend (API & Swagger UI) Adresi:** `http://localhost:8000/docs`

**Test İçin Örnek Kullanıcı Giriş Bilgileri:**
Giriş ekranında yer alan üst açılır menüden rol seçildiğinde kullanıcı adı ve şifre otomatik dolmaktadır. Manuel olarak girmek isterseniz:
* **Admin (Supervisor):** `admin` / `admin123`
* **Öğrenci Grubu:** `ogrenci` / `ogrenci123`
* **Okul Grubu:** `okul` / `okul123`
* **İşletme Grubu:** `isletme` / `isletme123`