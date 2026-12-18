import tempfile,os
from pathlib import Path
from datetime import date,timedelta

with tempfile.TemporaryDirectory() as tmp:
    os.environ.pop('MYSQL_DATABASE',None)
    os.environ['DB_FILE']=str(Path(tmp)/'test.db')
    os.environ['ADMIN_PASSWORD']='Gallery!2026'
    from app import app,init
    app.testing=True
    with app.app_context():
        init()
        init()
    c=app.test_client()
    def post(path,**fields):
        with c.session_transaction() as session:
            fields['token']=session['token']
        return c.post(path,data=fields,follow_redirects=True)
    assert c.get('/admin').status_code==302
    assert c.post('/login').status_code==400
    info=dict(login='demo26',password='Prints2026',full_name='Иванов Иван Иванович',phone='+79000000001',email='demo@example.test')
    for key in info:
        assert 'class="error"' in post('/register',**{**info,key:''}).text
    assert 'завершена' in post('/register',**info).text
    assert 'занят' in post('/register',**info).text
    assert 'Неверный' in post('/login',login='demo26',password='wrong').text
    assert 'Мои заказы' in post('/login',**info).text
    assert post('/status/1',status=2).status_code==403
    assert 'начиная с завтра' in post('/new',art='1',pickup='2001-01-01',payment='Картой').text
    for i in range(6):
        assert 'оформлен' in post('/new',art='1',pickup=str(date.today()+timedelta(days=1)),payment='Картой').text
    post('/logout')
    assert 'Далее' in post('/login',login='admin',password='Gallery!2026').text
    assert post('/status/1',status=7).status_code==400
    post('/status/1',status=2)
    assert c.get('/admin?status=2').text.count('<article>')==1
    post('/logout')
    post('/login',**info)
    assert 'В печати' in c.get('/orders?page=2').text
    print('OK')
