"""Локальная галерея печатной графики."""
import os
import re
import secrets
import sqlite3
from datetime import date, timedelta
from pathlib import Path
from flask import Flask, abort, flash, g, redirect, render_template, request, session
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY') or secrets.token_hex(32)
app.config.update(SESSION_COOKIE_SAMESITE='Lax', MAX_CONTENT_LENGTH=32768)
root = Path(__file__).parent
mysql = bool(os.getenv('MYSQL_DATABASE'))
if mysql:
    import pymysql
    Integrity = pymysql.IntegrityError
else:
    Integrity = sqlite3.IntegrityError


def db():
    if 'db' not in g:
        if mysql:
            g.db = pymysql.connect(host=os.getenv('MYSQL_HOST', 'localhost'),
                port=int(os.getenv('MYSQL_PORT','3306')), user=os.environ['MYSQL_USER'], password=os.getenv('MYSQL_PASSWORD',''),
                database=os.environ['MYSQL_DATABASE'], unix_socket=os.getenv('MYSQL_SOCKET'),
                cursorclass=pymysql.cursors.DictCursor, charset='utf8mb4', autocommit=True)
        else:
            g.db = sqlite3.connect(os.getenv('DB_FILE', str(root/'gallery.db')), isolation_level=None)
            g.db.row_factory = sqlite3.Row
            g.db.execute('PRAGMA foreign_keys=ON')
    return g.db


@app.teardown_appcontext
def close_db(error):
    if 'db' in g:
        g.db.close()


def run(sql, *values):
    cur = db().cursor()
    cur.execute(sql.replace('?', '%s') if mysql else sql, values)
    return cur


def init():
    sql = (root/'sql/01_schema.sql').read_text(encoding='utf8')
    if not mysql:
        sql = sql.replace('AUTO_INCREMENT','AUTOINCREMENT').replace('INSERT IGNORE','INSERT OR IGNORE')
    for stmt in sql.split(';'):
        if stmt.strip():
            run(stmt)
    if mysql:
        indexes = {i['Key_name'] for i in run('SHOW INDEX FROM orders').fetchall()}
    else:
        indexes = {i['name'] for i in run('PRAGMA index_list(orders)').fetchall()}
    for stmt in (root/'sql/02_indexes.sql').read_text().split(';'):
        if stmt.strip() and stmt.split()[2] not in indexes:
            run(stmt)
    if not run("SELECT id FROM users WHERE role='admin'").fetchone():
        run("INSERT INTO users(login,password_hash,full_name,phone,email,role) VALUES(?,?,?,?,?,?)",
            'admin', generate_password_hash(os.getenv('ADMIN_PASSWORD','Gallery!2026')),
            'Администратор галереи', '+70000000000','admin@example.test','admin')


@app.before_request
def prepare():
    if request.endpoint == 'static':
        return
    if request.method == 'POST' and not secrets.compare_digest(
            session.get('token','-').encode(), request.form.get('token','').encode()):
        abort(400)
    session.setdefault('token',secrets.token_hex(24))
    g.user = run('SELECT id,login,full_name,role FROM users WHERE id=?', session.get('uid')).fetchone()


def register(f, login, password):
    name = f.get('full_name','').strip()
    phone = re.sub(r'[ ()-]', '', f.get('phone',''))
    email = f.get('email','').strip()
    if not re.fullmatch(r'[a-z0-9_]{6,32}',login):
        return 'Логин должен содержать от 6 до 32 латинских букв, цифр или знаков подчёркивания.'
    if not 8 <= len(password) <= 128 or not any(c.isalpha() for c in password) or not any(c.isdigit() for c in password):
        return 'Введите от 8 до 128 символов, включая буквы и цифры.'
    if len(name)>100 or not re.fullmatch(r'[А-Яа-яЁёA-Za-z-]+( [А-Яа-яЁёA-Za-z-]+){2}',name) or not all(any(c.isalpha() for c in w) for w in name.split()):
        return 'Укажите фамилию, имя и отчество через пробел.'
    if not re.fullmatch(r'\+?[0-9]{10,15}',phone):
        return 'Укажите от 10 до 15 цифр в номере телефона.'
    if len(email)>120 or not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s.]+',email):
        return 'Проверьте адрес электронной почты.'
    try:
        run('INSERT INTO users(login,password_hash,full_name,phone,email) VALUES(?,?,?,?,?)',
            login, generate_password_hash(password), name, phone, email)
    except Integrity:
        return 'Этот логин уже занят.'


@app.route('/register', methods=['GET','POST'])
@app.route('/login', methods=['GET','POST'])
def auth():
    signup = request.path == '/register'
    if request.method == 'POST':
        f = request.form
        login = f.get('login','').strip().lower()
        password = f.get('password','')
        if signup:
            error = register(f,login,password)
            if not error:
                flash('Регистрация завершена. Войдите в личный кабинет.')
                return redirect('/login')
            flash(error,'error')
        else:
            user = run('SELECT * FROM users WHERE login=?',login).fetchone()
            if user and check_password_hash(user['password_hash'],password):
                session.clear()
                session['uid'] = user['id']
                return redirect('/admin' if user['role']=='admin' else '/orders')
            flash('Неверный логин или пароль.','error')
    return render_template('auth.html',signup=signup)


@app.post('/logout')
def logout():
    session.clear()
    return redirect('/')


@app.get('/')
def home():
    return render_template('home.html', art=run('SELECT * FROM artworks ORDER BY id').fetchall())


@app.route('/new', methods=['GET','POST'])
def new():
    if not g.user:
        return redirect('/login')
    if g.user['role'] != 'client':
        abort(403)
    art = run('SELECT * FROM artworks ORDER BY id').fetchall()
    tomorrow = date.today()+timedelta(days=1)
    if request.method == 'POST':
        f = request.form
        try:
            pickup = date.fromisoformat(f.get('pickup',''))
        except ValueError:
            pickup = date.min
        if pickup < tomorrow or f.get('art') not in [str(a['id']) for a in art] or f.get('payment') not in ['Картой','Наличными']:
            flash('Выберите работу, способ оплаты и дату начиная с завтра.','error')
        else:
            run('INSERT INTO orders(user_id,artwork_id,pickup,payment) VALUES(?,?,?,?)',
                g.user['id'], f['art'], pickup.isoformat(), f['payment'])
            flash('Заказ оформлен.')
            return redirect('/orders')
    return render_template('new.html',art=art,tomorrow=tomorrow,selected=request.values.get('art','1'))


@app.get('/orders')
@app.get('/admin')
def orders():
    if not g.user:
        return redirect('/login')
    admin = request.path == '/admin'
    if admin != (g.user['role']=='admin'):
        abort(403)
    status = request.args.get('status',0,type=int)
    page = min(100000,max(1,request.args.get('page',1,type=int)))
    where, args = ('',[]) if admin else (' WHERE o.user_id=?',[g.user['id']])
    if admin and status:
        where, args = ' WHERE o.status_id=?',[status]
    sql = """SELECT o.*, u.login, a.title, a.price, a.image, s.title AS state
             FROM orders o JOIN artworks a ON a.id=o.artwork_id
             JOIN users u ON u.id=o.user_id JOIN statuses s ON s.id=o.status_id"""
    rows = run(sql+where+' ORDER BY o.id DESC LIMIT 6 OFFSET ?',*args,5*(page-1)).fetchall()
    return render_template('orders.html',admin=admin,rows=rows[:5],more=len(rows)>5,
        states=run('SELECT * FROM statuses ORDER BY id').fetchall(),status=status,page=page)


@app.post('/status/<int:oid>')
def update(oid):
    if not g.user or g.user['role']!='admin':
        abort(403)
    sid = request.form.get('status',type=int)
    if sid not in (1,2,3,4):
        abort(400)
    if not run('SELECT id FROM orders WHERE id=?',oid).fetchone():
        abort(404)
    run('UPDATE orders SET status_id=? WHERE id=?',sid,oid)
    flash(f'Статус заказа № {oid} сохранён.')
    return redirect('/admin?status=%d&page=%d' % (request.args.get('status',0,type=int),request.args.get('page',1,type=int)))


if __name__ == '__main__':
    with app.app_context():
        init()
    app.run(port=5050)
