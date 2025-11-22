import os
from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from functools import wraps
from datetime import datetime

app = Flask(__name__)
app.secret_key = "very_secret_key"
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///blog.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

UPLOAD_FOLDER = 'static/uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

db = SQLAlchemy(app)


# --- MODELLER ---

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='Reader')
    is_approved = db.Column(db.Boolean, default=True)
    is_banned = db.Column(db.Boolean, default=False)
    is_reported = db.Column(db.Boolean, default=False)

    # YENİ: ADMIN KİLİTLERİ (Admin işlem yaparsa Moderatör değiştiremez)
    banned_by_admin = db.Column(db.Boolean, default=False)
    role_set_by_admin = db.Column(db.Boolean, default=False)

    articles = db.relationship('Article', backref='author', lazy=True)
    notifications = db.relationship('Notification', backref='user', lazy=True)
    comments = db.relationship('Comment', backref='author', lazy=True)


class Article(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    content = db.Column(db.Text, nullable=False)
    author_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_date = db.Column(db.DateTime, default=datetime.now)
    updated_date = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    image_url = db.Column(db.String(100), nullable=True)
    status = db.Column(db.String(20), default='published')

    comments = db.relationship('Comment', backref='article', lazy=True, cascade="all, delete")
    likes = db.relationship('Like', backref='article', lazy=True, cascade="all, delete")


class Comment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.Text, nullable=False)
    date = db.Column(db.DateTime, default=datetime.now)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    article_id = db.Column(db.Integer, db.ForeignKey('article.id'), nullable=False)
    parent_id = db.Column(db.Integer, db.ForeignKey('comment.id'), nullable=True)
    replies = db.relationship('Comment', backref=db.backref('parent', remote_side=[id]), lazy='dynamic')


class Notification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    message = db.Column(db.String(255), nullable=False)
    is_read = db.Column(db.Boolean, default=False)
    date = db.Column(db.DateTime, default=datetime.now)
    article_id = db.Column(db.Integer, nullable=True)
    link = db.Column(db.String(200), nullable=True)


class Like(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    article_id = db.Column(db.Integer, db.ForeignKey('article.id'), nullable=False)


# --- YARDIMCI FONKSİYON: YÖNETİME BİLDİRİM GÖNDER ---
def notify_management(message, article_id=None, link=None, roles=['Admin', 'Moderator']):
    # DÜZELTME: Parametre olarak gelen 'roles' listesini kullanıyoruz
    managers = User.query.filter(User.role.in_(roles)).all()
    for manager in managers:
        if manager.id != session.get('user_id'):
            notif = Notification(user_id=manager.id, message=message, article_id=article_id, link=link)
            db.session.add(notif)


# --- CONTEXT PROCESSOR ---
@app.context_processor
def inject_notifications():
    if 'user_id' in session:
        unread_count = Notification.query.filter_by(user_id=session['user_id'], is_read=False).count()
        return dict(unread_count=unread_count)
    return dict(unread_count=0)


# --- YETKİLENDİRME ---

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash("Giriş yapmalısınız.", "danger")
            return redirect(url_for('login'))

        user = User.query.get(session['user_id'])
        if user and user.is_banned:
            session.clear()
            flash("Hesabınız yasaklanmıştır (Ban).", "danger")
            return redirect(url_for('login'))

        return f(*args, **kwargs)

    return decorated_function


def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get('role') not in ['Admin', 'Moderator']:
            flash("Yetkisiz alan.", "danger")
            return redirect(url_for('index'))
        return f(*args, **kwargs)

    return decorated_function


def author_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get('role') not in ['Author', 'Admin', 'Moderator']:
            flash("Yazma yetkiniz yok.", "warning")
            return redirect(url_for('index'))
        if session['role'] == 'Author' and not session.get('is_approved'):
            flash("Hesabınız onay bekliyor.", "info")
            return redirect(url_for('index'))
        return f(*args, **kwargs)

    return decorated_function


# --- ROUTE'LAR ---

@app.route('/')
def index():
    keyword = request.args.get('q')
    query = Article.query.filter_by(status='published')
    if keyword:
        query = query.filter((Article.title.contains(keyword)) | (Article.content.contains(keyword)))
    all_articles = query.order_by(Article.created_date.desc()).all()
    return render_template('index.html', articles=all_articles)


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        role = request.form.get('role')
        hashed_pw = generate_password_hash(password, method='pbkdf2:sha256')
        approval_status = False if role == 'Author' else True

        new_user = User(username=username, password_hash=hashed_pw, role=role, is_approved=approval_status)
        try:
            db.session.add(new_user)

            if role == 'Author':
                flash("Kayıt başarılı! Onay bekleniyor.", "info")
                notify_management(f"Yeni yazar başvurusu: {username}. Onayınızı bekliyor.", link=url_for('admin_panel'))
            else:
                flash("Kayıt başarılı!", "success")

            db.session.commit()
            return redirect(url_for('login'))
        except:
            flash("Kullanıcı adı alınmış.", "danger")
    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password_hash, password):
            if user.is_banned:
                flash("Hesabınız yasaklanmıştır. Giriş yapamazsınız.", "dark")
                return redirect(url_for('login'))

            session['user_id'] = user.id
            session['username'] = user.username
            session['role'] = user.role
            session['is_approved'] = user.is_approved
            return redirect(url_for('index'))
        else:
            flash("Hatalı giriş.", "danger")
    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


# --- ADMIN İŞLEMLERİ ---

@app.route('/admin')
@login_required
@admin_required
def admin_panel():
    pending_authors = User.query.filter_by(role='Author', is_approved=False).all()
    suspended_articles = Article.query.filter_by(status='suspended').all()
    pending_articles = Article.query.filter_by(status='pending').all()

    # Admin kendini hariç herkesi görsün
    all_users = User.query.filter(User.username != session['username']).all()

    return render_template('admin_panel.html',
                           pending_users=pending_authors,
                           suspended_articles=suspended_articles,
                           pending_articles=pending_articles,
                           all_users=all_users)


@app.route('/admin/ban_user/<int:id>')
@login_required
@admin_required
def ban_user(id):
    target_user = User.query.get_or_404(id)

    # Yetki Kontrolü
    if session['role'] == 'Moderator' and target_user.role in ['Admin', 'Moderator']:
        flash("Yetkiniz yetersiz.", "danger")
        return redirect(url_for('admin_panel'))

    target_user.is_banned = True

    # YENİ: Admin banlarsa kilit koy
    if session['role'] == 'Admin':
        target_user.banned_by_admin = True

    msg = "Hesabınız yönetici tarafından yasaklandı (BAN)."
    db.session.add(Notification(user_id=target_user.id, message=msg))

    db.session.commit()
    flash("Kullanıcı yasaklandı.", "dark")
    return redirect(url_for('admin_panel'))


@app.route('/admin/unban_user/<int:id>')
@login_required
@admin_required
def unban_user(id):
    target_user = User.query.get_or_404(id)

    # YENİ: Admin kilitlediyse Moderatör açamaz
    if session['role'] == 'Moderator' and target_user.banned_by_admin:
        flash("Bu yasak Admin tarafından konulmuştur. Moderatör kaldıramaz.", "danger")
        return redirect(url_for('admin_panel'))

    if session['role'] == 'Moderator' and target_user.role in ['Admin', 'Moderator']:
        return redirect(url_for('admin_panel'))

    target_user.is_banned = False
    target_user.banned_by_admin = False  # Kilit açıldı

    msg = "Müjde! Yasağınız kaldırıldı."
    db.session.add(Notification(user_id=target_user.id, message=msg))

    db.session.commit()
    flash("Yasak kaldırıldı.", "success")
    return redirect(url_for('admin_panel'))


@app.route('/admin/change_role/<int:id>/<string:new_role>')
@login_required
@admin_required
def change_role(id, new_role):
    user = User.query.get_or_404(id)

    # 1. Admin Kilidi ve Yetki Kontrolü
    if session['role'] == 'Moderator':
        if user.role == 'Admin' or new_role == 'Admin':
            flash("Yetkisiz rol değişimi.", "danger")
            return redirect(url_for('admin_panel'))

        # YENİ: Admin tarafından verilen rol değiştirilemez
        if user.role_set_by_admin:
            flash("Bu yetki Admin tarafından verilmiştir. Değiştiremezsiniz.", "danger")
            return redirect(url_for('admin_panel'))

    # 2. Rolü Değiştir ve Kilitle
    user.role = new_role
    user.is_approved = True

    # YENİ: Admin değiştirirse kilit koy, başkasıysa kilidi kaldır
    if session['role'] == 'Admin':
        user.role_set_by_admin = True
    else:
        user.role_set_by_admin = False

    msg = f"Tebrikler! Yetki seviyeniz güncellendi. Yeni Rolünüz: {new_role}"
    db.session.add(Notification(user_id=user.id, message=msg))

    db.session.commit()
    flash("Rol değiştirildi.", "success")
    return redirect(url_for('admin_panel'))


@app.route('/admin/report_moderator/<int:id>')
@login_required
@admin_required
def report_moderator(id):
    if id == session.get('user_id'):
        flash("Kendinizi raporlayamazsınız.", "warning")
        return redirect(url_for('admin_panel'))

    target = User.query.get_or_404(id)
    target.is_reported = True

    msg = f"⚠️ DİKKAT: Moderatör {session['username']}, diğer Moderatör {target.username} kullanıcısını rapor etti!"
    # Sadece Adminlere gitmesi için roles=['Admin'] kullanıyoruz
    notify_management(msg, link=url_for('admin_panel'), roles=['Admin'])

    db.session.commit()
    flash("Raporlandı.", "info")
    return redirect(url_for('admin_panel'))


@app.route('/admin/clear_report/<int:id>')
@login_required
@admin_required
def clear_report(id):
    user = User.query.get_or_404(id)
    user.is_reported = False
    db.session.commit()
    flash("Rapor işareti kaldırıldı.", "success")
    return redirect(url_for('admin_panel'))


@app.route('/admin/suspend_article/<int:id>')
@login_required
@admin_required
def suspend_article(id):
    article = Article.query.get_or_404(id)
    article.status = 'suspended'
    msg = f"'{article.title}' başlıklı makaleniz yönetici tarafından askıya alındı."
    notif = Notification(user_id=article.author_id, message=msg, article_id=article.id)
    db.session.add(notif)
    db.session.commit()
    flash("Makale askıya alındı.", "warning")
    return redirect(url_for('article_detail', id=id))


@app.route('/admin/publish_article/<int:id>')
@login_required
@admin_required
def publish_article(id):
    article = Article.query.get_or_404(id)
    article.status = 'published'
    msg = f"'{article.title}' başlıklı makaleniz yayına alındı."
    notif = Notification(user_id=article.author_id, message=msg, article_id=article.id)
    db.session.add(notif)
    db.session.commit()
    flash("Makale yayına alındı.", "success")
    return redirect(url_for('article_detail', id=id))


@app.route('/admin/approve/<int:id>')
@login_required
@admin_required
def approve_author(id):
    user = User.query.get_or_404(id)
    user.is_approved = True
    msg = f"Tebrikler Sayın {user.username}! Yazar başvurunuz onaylandı."
    notif = Notification(user_id=user.id, message=msg, link=url_for('add_article'))
    db.session.add(notif)
    db.session.commit()
    flash("Onaylandı.", "success")
    return redirect(url_for('admin_panel'))


@app.route('/admin/reject/<int:id>')
@login_required
@admin_required
def reject_author(id):
    user = User.query.get_or_404(id)
    user.role = 'Reader'
    user.is_approved = True
    db.session.commit()
    flash("Reddedildi.", "warning")
    return redirect(url_for('admin_panel'))


@app.route('/admin/delete_article/<int:id>')
@login_required
@admin_required
def admin_delete_article(id):
    article = Article.query.get_or_404(id)
    db.session.delete(article)
    db.session.commit()
    flash("Makale silindi.", "danger")
    return redirect(url_for('index'))


# --- YAZAR, BİLDİRİM, YORUM VE BEĞENİ ---

@app.route('/notifications')
@login_required
def notifications():
    user_notifs = Notification.query.filter_by(user_id=session['user_id']).order_by(Notification.date.desc()).all()
    for n in user_notifs: n.is_read = True
    db.session.commit()
    return render_template('notifications.html', notifications=user_notifs)


@app.route('/my_articles')
@login_required
@author_required
def my_articles():
    articles = Article.query.filter_by(author_id=session['user_id']).order_by(Article.created_date.desc()).all()
    return render_template('my_articles.html', articles=articles)


@app.route('/article/<int:id>')
def article_detail(id):
    article = Article.query.get_or_404(id)
    if article.status != 'published':
        if not session.get('user_id'): return redirect(url_for('index'))
        is_auth = (int(session.get('user_id')) == article.author_id)
        is_mgmt = (session.get('role') in ['Admin', 'Moderator'])
        if not (is_auth or is_mgmt): return redirect(url_for('index'))
    is_liked = False
    if 'user_id' in session:
        like_check = Like.query.filter_by(user_id=session['user_id'], article_id=id).first()
        if like_check: is_liked = True
    return render_template('article_detail.html', article=article, is_liked=is_liked)


@app.route('/add_article', methods=['GET', 'POST'])
@login_required
@author_required
def add_article():
    if request.method == 'POST':
        title = request.form.get('title')
        content = request.form.get('content')
        file = request.files.get('file')
        filename = None
        if file and file.filename != '':
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
        new_article = Article(title=title, content=content, author_id=session['user_id'], image_url=filename,
                              status='published')
        db.session.add(new_article)
        db.session.commit()
        flash("Yayınlandı.", "success")
        return redirect(url_for('index'))
    return render_template('add_article.html')


@app.route('/article/edit/<int:id>', methods=['GET', 'POST'])
@login_required
@author_required
def edit_article(id):
    article = Article.query.get_or_404(id)
    if article.author_id != session['user_id']: return redirect(url_for('index'))

    if request.method == 'POST':
        article.title = request.form.get('title')
        article.content = request.form.get('content')
        file = request.files.get('file')
        if file and file.filename != '':
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            article.image_url = filename

        if article.status == 'suspended':
            article.status = 'pending'
            flash("Makaleniz düzenlendi ve yönetici onayına gönderildi.", "info")
            notify_management(f"'{article.title}' düzenlendi ve onay bekliyor.", link=url_for('admin_panel'))
        else:
            flash("Güncellendi.", "success")

        db.session.commit()
        return redirect(url_for('my_articles'))

    return render_template('edit_article.html', article=article)


@app.route('/article/delete/<int:id>')
@login_required
@author_required
def delete_article(id):
    article = Article.query.get_or_404(id)
    if article.author_id != session['user_id'] and session['role'] not in ['Admin', 'Moderator']:
        return redirect(url_for('index'))

    db.session.delete(article)
    db.session.commit()
    flash("Silindi.", "info")
    return redirect(url_for('index'))


@app.route('/comment/delete/<int:id>')
@login_required
def delete_comment(id):
    comment = Comment.query.get_or_404(id)
    article_id = comment.article_id
    is_comment_owner = (session['user_id'] == comment.user_id)
    is_article_owner = (session['user_id'] == comment.article.author_id)
    is_management = (session['role'] in ['Admin', 'Moderator'])
    if is_comment_owner or is_article_owner or is_management:
        db.session.delete(comment)
        db.session.commit()
        flash("Yorum silindi.", "info")
    else:
        flash("Yetkisiz işlem.", "danger")
    return redirect(url_for('article_detail', id=article_id))


@app.route('/article/<int:article_id>/comment', methods=['POST'])
@login_required
def add_comment(article_id):
    content = request.form.get('content')
    parent_id = request.form.get('parent_id')
    if not content: return redirect(url_for('article_detail', id=article_id))

    parent_id = int(parent_id) if parent_id else None
    new_comment = Comment(content=content, user_id=session['user_id'], article_id=article_id, parent_id=parent_id)
    db.session.add(new_comment)

    article = Article.query.get(article_id)
    if article.author_id != session['user_id']:
        msg = f"{session['username']} makalenize yorum yaptı."
        db.session.add(Notification(user_id=article.author_id, message=msg, article_id=article_id))
    if parent_id:
        parent_comment = Comment.query.get(parent_id)
        if parent_comment and parent_comment.user_id != session['user_id']:
            msg = f"{session['username']} senin yorumuna yanıt verdi."
            if parent_comment.user_id != article.author_id:
                db.session.add(Notification(user_id=parent_comment.user_id, message=msg, article_id=article_id))
    db.session.commit()
    flash("Yorum eklendi.", "success")
    return redirect(url_for('article_detail', id=article_id))


@app.route('/article/like/<int:id>')
@login_required
def like_article(id):
    article = Article.query.get_or_404(id)
    existing_like = Like.query.filter_by(user_id=session['user_id'], article_id=id).first()
    if existing_like:
        db.session.delete(existing_like)
        db.session.commit()
    else:
        new_like = Like(user_id=session['user_id'], article_id=id)
        db.session.add(new_like)
        if article.author_id != session['user_id']:
            msg = f"{session['username']} makalenizi beğendi: '{article.title}'"
            db.session.add(Notification(user_id=article.author_id, message=msg, article_id=id))
        db.session.commit()
    return redirect(url_for('article_detail', id=id))


@app.route('/change-password', methods=['GET', 'POST'])
@login_required
def change_password():
    if request.method == 'POST':
        current_password = request.form.get('current_password')
        new_password = request.form.get('new_password')
        confirm_password = request.form.get('confirm_password')
        user = User.query.get(session['user_id'])
        if not check_password_hash(user.password_hash, current_password):
            flash("Mevcut parolanızı yanlış girdiniz.", "danger")
            return redirect(url_for('change_password'))
        if new_password != confirm_password:
            flash("Yeni parolalar birbiriyle uyuşmuyor.", "warning")
            return redirect(url_for('change_password'))
        user.password_hash = generate_password_hash(new_password, method='pbkdf2:sha256')
        db.session.commit()
        flash("Parola güncellendi.", "success")
        return redirect(url_for('index'))
    return render_template('change_password.html')


def create_initial_admin():
    admin = User.query.filter_by(username='admin').first()
    if not admin:
        hashed_pw = generate_password_hash('admin123', method='pbkdf2:sha256')
        new_admin = User(username='admin', password_hash=hashed_pw, role='Admin', is_approved=True)
        db.session.add(new_admin)
        db.session.commit()
        print(">> Admin oluşturuldu.")


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        create_initial_admin()
    app.run(debug=True)