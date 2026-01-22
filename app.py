from flask import Flask, render_template, request, redirect, url_for, flash
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from flask_admin import Admin, AdminIndexView, expose
from flask_admin.contrib.sqla import ModelView
from models import db, User, Post
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///blog.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Инициализация расширений
db.init_app(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'admin_login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# Пользовательские представления для Flask-Admin
class SecureModelView(ModelView):
    """Базовое представление с проверкой прав доступа"""
    def is_accessible(self):
        return current_user.is_authenticated and current_user.is_admin
    
    def inaccessible_callback(self, name, **kwargs):
        return redirect(url_for('admin_login'))


class SecureAdminIndexView(AdminIndexView):
    """Главная страница админки с проверкой прав"""
    @expose('/')
    def index(self):
        if not current_user.is_authenticated or not current_user.is_admin:
            return redirect(url_for('admin_login'))
        
        posts_count = Post.query.count()
        published_count = Post.query.filter_by(published=True).count()
        users_count = User.query.count()
        
        return self.render('admin/dashboard.html', 
                         posts_count=posts_count,
                         published_count=published_count,
                         users_count=users_count)


class PostAdminView(SecureModelView):
    """Представление для управления постами"""
    column_list = ['title', 'author.username', 'published', 'created_at']
    column_searchable_list = ['title', 'content']
    column_filters = ['published', 'created_at', 'author.username']
    column_labels = {'author.username': 'Автор'}
    form_excluded_columns = ['created_at', 'updated_at']
    
    def on_model_change(self, form, model, is_created):
        if not model.slug:
            # Простая генерация slug из заголовка
            model.slug = model.title.lower().replace(' ', '-')


class UserAdminView(SecureModelView):
    """Представление для управления пользователями"""
    column_list = ['username', 'email', 'is_admin', 'created_at']
    column_searchable_list = ['username', 'email']
    column_filters = ['is_admin', 'created_at']
    form_excluded_columns = ['password_hash', 'posts', 'created_at']
    
    def on_model_change(self, form, model, is_created):
        if is_created and hasattr(form, 'password'):
            # При создании устанавливаем пароль
            if form.password.data:
                model.set_password(form.password.data)


# Инициализация Flask-Admin
admin = Admin(app, name='Админ-панель блога', template_mode='bootstrap4', 
              index_view=SecureAdminIndexView())
admin.add_view(PostAdminView(Post, db.session, name='Посты'))
admin.add_view(UserAdminView(User, db.session, name='Пользователи'))


# Публичные маршруты блога
@app.route('/')
def index():
    """Главная страница блога"""
    page = request.args.get('page', 1, type=int)
    posts = Post.query.filter_by(published=True)\
        .order_by(Post.created_at.desc())\
        .paginate(page=page, per_page=10, error_out=False)
    return render_template('index.html', posts=posts)


@app.route('/post/<slug>')
def post_detail(slug):
    """Страница отдельного поста"""
    post = Post.query.filter_by(slug=slug, published=True).first_or_404()
    return render_template('post.html', post=post)


# Маршруты для авторизации
@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    """Страница входа в админ-панель"""
    if current_user.is_authenticated:
        return redirect('/admin')
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password) and user.is_admin:
            login_user(user)
            flash('Вы успешно вошли в систему!', 'success')
            return redirect('/admin')
        else:
            flash('Неверное имя пользователя или пароль', 'error')
    
    return render_template('admin/login.html')


@app.route('/admin/logout')
@login_required
def admin_logout():
    """Выход из админ-панели"""
    logout_user()
    flash('Вы вышли из системы', 'info')
    return redirect(url_for('index'))


def init_db():
    """Инициализация базы данных"""
    with app.app_context():
        db.create_all()
        
        # Создаём админа по умолчанию, если его нет
        if not User.query.filter_by(username='admin').first():
            admin_user = User(
                username='admin',
                email='admin@example.com',
                is_admin=True
            )
            admin_user.set_password('admin')
            db.session.add(admin_user)
            
            # Создаём несколько примеров постов
            sample_posts = [
                Post(
                    title='Добро пожаловать в мой блог!',
                    slug='welcome',
                    content='Это мой первый пост. Здесь я буду делиться своими мыслями и идеями.',
                    excerpt='Приветственный пост в блоге',
                    published=True,
                    author=admin_user
                ),
                Post(
                    title='О Flask и Python',
                    slug='about-flask',
                    content='Flask - это микрофреймворк для создания веб-приложений на Python. Он простой, гибкий и мощный.',
                    excerpt='Краткий обзор Flask',
                    published=True,
                    author=admin_user
                ),
                Post(
                    title='Черновик поста',
                    slug='draft-post',
                    content='Это черновик, который пока не опубликован.',
                    excerpt='Неопубликованный пост',
                    published=False,
                    author=admin_user
                )
            ]
            
            for post in sample_posts:
                db.session.add(post)
            
            db.session.commit()
            print('База данных инициализирована!')
            print('Логин: admin')
            print('Пароль: admin')


if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=5000, debug=True)

