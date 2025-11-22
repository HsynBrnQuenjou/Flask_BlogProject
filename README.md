# B6 Modern Flask Blog Sistemi (Multi-Role & CMS)

Bu proje, **Python Flask** altyapısı kullanılarak geliştirilmiş, kapsamlı bir **İçerik Yönetim Sistemi (CMS)** ve Blog platformudur.

Proje; **Admin**, **Moderatör**, **Yazar** ve **Okuyucu** olmak üzere 4 farklı kullanıcı rolüne, gelişmiş yetki matrisine, banlama/raporlama sistemine ve tam teşekküllü bir yönetim paneline sahiptir.

---

## 🖼️ Projeden Kareler

### 1. Gelişmiş Yönetim Paneli (Admin Dashboard)
Adminler buradan onay bekleyen yazarları görebilir, kullanıcıları banlayabilir, raporlanan moderatörleri inceleyebilir, makaleleri askıya alabilir ve kullanıcı rollerini (Terfi/Düşürme) değiştirebilir.
<img src="screenshots/manage_panel.png" alt="Yönetim Paneli" width="800">

### 2. Zengin İçerik Editörü (CKEditor)
Yazarlar, gelişmiş metin editörü (kalın, italik, liste vb.) ve kapak fotoğrafı yükleme özelliği ile içeriklerini profesyonelce hazırlayabilirler.
<img src="screenshots/create_article.png" alt="Makale Ekleme" width="800">

### 3. Makale Detay ve Etkileşim
Kullanıcılar makaleleri okuyabilir, beğenebilir, yorum yapabilir ve diğer yorumlara cevap vererek (Thread yapısı) tartışmaya katılabilirler. Admin ve yazarlar buradan içerik yönetimini (Düzenle/Sil/Askıya Al) yapabilir.
<img src="screenshots/article_detail2.png" alt="Makale Detay" width="800">

### 4. Bildirim Merkezi
Kullanıcılar; rol değişiklikleri, makale durumları (askı/onay), yeni yorumlar ve beğeniler hakkında anlık bildirim alırlar. Bildirimlerdeki butonlar ile ilgili içeriğe direkt gidebilirler.
<img src="screenshots/notifications.png" alt="Bildirimler" width="800">

### 5. Arama ve Filtreleme
Kullanıcılar anasayfadaki arama çubuğu ile makale başlıklarında veya içeriklerinde geçen kelimelere göre anlık filtreleme yapabilirler.
<img src="screenshots/search.png" alt="Arama Özelliği" width="800">

### 6. Güvenlik ve Hesap Ayarları
Kullanıcılar şifrelerini güvenli bir şekilde değiştirebilirler. Şifreler veritabanında hashlenmiş (kriptolanmış) olarak saklanır.
<img src="screenshots/change_password.png" alt="Şifre Değiştirme" width="800">

---

## ✨ Özellikler

### 👤 Kullanıcı Rolleri ve Yetkiler
* **Okuyucu (Reader):** Makaleleri okuyabilir, yorum yapabilir, beğenebilir.
* **Yazar (Author):**
    * Kayıt olduğunda **"Onay Bekleyen"** statüsünde başlar (Admin onayı gerekir).
    * Onaylandıktan sonra makale yazabilir, düzenleyebilir ve silebilir.
    * Makalesi askıya alınırsa düzenleyip tekrar onaya gönderebilir.
* **Moderatör (Moderator):**
    * Okuyucu ve Yazarları banlayabilir.
    * Uygunsuz makaleleri **askıya alabilir**.
    * Diğer moderatörleri Admine **raporlayabilir** (kendini raporlayamaz).
* **Yönetici (Admin):**
    * Tam yetkiye sahiptir (God Mode).
    * Kullanıcı rollerini değiştirebilir.
    * Banlanmış kullanıcıları ve raporlanmış moderatörleri yönetir.
    * **Admin Kilidi:** Admin tarafından yapılan işlemleri moderatörler değiştiremez.

### 🛠 Teknik Özellikler
* **Backend:** Python, Flask, Jinja2
* **Veritabanı:** SQLite, SQLAlchemy (ORM)
* **Güvenlik:** Werkzeug Security (Hash), Role-Based Access Control (RBAC)
* **Frontend:** Bootstrap 5, FontAwesome, Özel CSS
* **Editör:** CKEditor 4 Entegrasyonu

## 📦 Kurulum

1.  **Repoyu Klonlayın:**
    ```bash
    git clone https://github.com/HsynBrnQuenjou/Flask_BlogProject.git
    cd Flask_BlogProject
    ```

2.  **Gerekli Kütüphaneleri Yükleyin:**
    ```bash
    pip install flask flask-sqlalchemy werkzeug
    ```

3.  **Uygulamayı Başlatın:**
    ```bash
    python app.py
    ```
    *Not: Uygulama ilk çalıştığında veritabanını ve varsayılan Admin hesabını otomatik oluşturur.*

4.  **Tarayıcıda Açın:**
    `http://127.0.0.1:5000/`

## 🔑 Varsayılan Giriş Bilgileri

* **Kullanıcı Adı:** `admin`
* **Parola:** `admin123`

---
**Geliştirici:** Baran Hüseyin KENÇÜ