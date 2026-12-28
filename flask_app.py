from datetime import datetime
from flask import Flask, Response, jsonify, redirect, render_template_string, request, session, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import urllib.parse

app = Flask(__name__)
import os
app.secret_key = os.environ.get('SECRET_KEY', 'dev-only-change-me')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///alqalaa.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(250), nullable=False)
    role = db.Column(db.String(50), nullable=False, default='user')

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            flash('عذراً، هذه الصلاحية (الإضافة والحذف) مخصصة للمدير (Admin) فقط!')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

class CustomerOrder(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    item_type = db.Column(db.String(100), nullable=False)
    length = db.Column(db.Float)
    shoulder = db.Column(db.Float)
    chest = db.Column(db.Float)
    sleeve = db.Column(db.Float)
    notes = db.Column(db.Text)
    total_price = db.Column(db.Float, nullable=False)
    paid_amount = db.Column(db.Float, nullable=False)
    worker_wage = db.Column(db.Float, default=0.0)
    status = db.Column(db.String(50), default='قيد التجهيز')
    date = db.Column(db.DateTime, default=datetime.utcnow)

class FabricPurchase(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    fabric_name = db.Column(db.String(100), nullable=False)
    supplier = db.Column(db.String(100))
    cost = db.Column(db.Float, nullable=False)
    date = db.Column(db.DateTime, default=datetime.utcnow)

class WorkerWage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    worker_name = db.Column(db.String(100), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    notes = db.Column(db.Text)
    date = db.Column(db.DateTime, default=datetime.utcnow)

class Receipt(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    receipt_type = db.Column(db.String(50))
    party_name = db.Column(db.String(100))
    date = db.Column(db.String(50), default=lambda: datetime.now().strftime('%Y-%m-%d %H:%M'))
    notes = db.Column(db.Text)
    items = db.relationship('ReceiptItem', backref='receipt', cascade='all, delete-orphan')

class ReceiptItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    receipt_id = db.Column(db.Integer, db.ForeignKey('receipt.id'), nullable=False)
    item_name = db.Column(db.String(100))
    quantity = db.Column(db.Float)
    price = db.Column(db.Float, default=0.0)
    paid = db.Column(db.Float, default=0.0)
    size = db.Column(db.String(50))

with app.app_context():
    db.create_all()
    if not User.query.filter_by(username='nasser1212').first():
        admin_user = User(
            username='nasser1212',
            password=generate_password_hash('NasserAL12'),
            role='admin'
        )
        db.session.add(admin_user)
        db.session.commit()

@app.route('/manifest.json')
def manifest():
    return jsonify({
        "name": "معمل القلعة للتجهيزات والخياطة",
        "short_name": "معمل القلعة",
        "start_url": "/",
        "display": "standalone",
        "background_color": "#121212",
        "theme_color": "#d4af37",
        "icons": [{"src": "/static/icon-192.png", "sizes": "192x192", "type": "image/png"}]
    })

@app.route('/sw.js')
def service_worker():
    return Response("self.addEventListener('fetch', function(e) {});", mimetype='application/javascript')

LOGIN_TEMPLATE = """
<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>تسجيل الدخول - معمل القلعة</title>
    <style>
        body { font-family: Tahoma, sans-serif; background: #121212; height: 100vh; display: flex; justify-content: center; align-items: center; margin: 0; color: #fff; }
        .login-box { background: #1e1e1e; padding: 30px; border-radius: 10px; border: 1px solid #d4af37; width: 320px; text-align: center; }
        input { width: 100%; padding: 10px; margin: 10px 0; background: #121212; border: 1px solid #555; color: #fff; border-radius: 5px; box-sizing: border-box; }
        button { width: 100%; background: #d4af37; color: #121212; font-weight: bold; border: none; padding: 12px; border-radius: 5px; cursor: pointer; margin-top: 10px; }
        .error { color: #e74c3c; font-size: 13px; margin-top: 10px; }
    </style>
</head>
<body>
    <div class="login-box">
        <h2 style="color: #d4af37;">معمل القلعة</h2>
        <form method="POST">
            <input type="text" name="username" placeholder="اسم المستخدم" required>
            <input type="password" name="password" placeholder="كلمة المرور" required>
            <button type="submit">دخول للنظام</button>
        </form>
        {% if error %}<p class="error">{{ error }}</p>{% endif %}
    </div>
</body>
</html>
"""

APP_TEMPLATE = """
<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>معمل القلعة - النظام المحاسبي الشامل</title>
    <style>
        body { font-family: Tahoma, sans-serif; background: #121212; margin: 0; padding: 15px; color: #e0e0e0; }
        .container { max-width: 1100px; margin: auto; background: #1e1e1e; padding: 20px; border-radius: 10px; border: 1px solid #d4af37; }
        .header-box { text-align: center; margin-bottom: 25px; border-bottom: 2px solid #d4af37; padding-bottom: 15px; position: relative; }
        .logout-btn { position: absolute; left: 0; top: 0; background: #c0392b; color: white; padding: 6px 12px; border-radius: 5px; text-decoration: none; font-size: 12px; }
        .admin-btn { position: absolute; left: 65px; top: 0; background: #2980b9; color: white; padding: 6px 12px; border-radius: 5px; text-decoration: none; font-size: 12px; }
        h1 { color: #d4af37; margin: 10px 0 5px 0; font-size: 22px; }
        .dashboard { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin-bottom: 25px; }
        .card { background: #252525; border: 1px solid #d4af37; padding: 12px; border-radius: 8px; text-align: center; }
        .card h3 { margin: 0 0 5px 0; font-size: 12px; color: #aaa; }
        .card p { margin: 0; font-size: 16px; font-weight: bold; color: #d4af37; }
        .actions-panel { background: #252525; border: 1px solid #d4af37; padding: 15px; border-radius: 8px; margin-bottom: 25px; text-align: center; }
        .actions-panel a { display: inline-block; margin: 5px; padding: 10px 15px; background: #d4af37; color: #121212; font-weight: bold; text-decoration: none; border-radius: 5px; font-size: 13px; }
        .whatsapp-btn { background: #27ae60 !important; color: white !important; }
        h2 { color: #d4af37; border-bottom: 1px solid #444; padding-bottom: 8px; margin-top: 25px; font-size: 17px; }
        form.data-form { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; background: #252525; padding: 15px; border-radius: 8px; margin-bottom: 20px; border: 1px solid #444; }
        .full-width { grid-column: span 2; }
        label { font-weight: bold; color: #d4af37; font-size: 12px; display: block; margin-bottom: 4px; }
        input, select, textarea { width: 100%; padding: 9px; background: #121212; border: 1px solid #555; color: #fff; border-radius: 5px; box-sizing: border-box; font-size: 14px; }
        button.submit-btn { background: #d4af37; color: #121212; font-weight: bold; border: none; padding: 12px; font-size: 15px; border-radius: 5px; cursor: pointer; grid-column: span 2; }
        .table-responsive { overflow-x: auto; }
        table { width: 100%; border-collapse: collapse; margin-top: 10px; font-size: 12px; background: #141414; }
        th, td { border: 1px solid #444; padding: 8px; text-align: center; }
        th { background: #d4af37; color: #121212; }
        tr:nth-child(even) { background: #222; }
        .badge { padding: 4px 8px; border-radius: 4px; color: #fff; font-size: 11px; font-weight: bold; }
        .pending { background: #b9770e; }
        .ready { background: #196f3d; }
        .btn-view { padding: 5px 10px; background: #2980b9; color: white; text-decoration: none; border-radius: 4px; font-weight: bold; display: inline-block; }
        .btn-del { padding: 4px 8px; background: #c0392b; color: white; border: none; border-radius: 4px; font-weight: bold; cursor: pointer; }
        .alert { background: #27ae60; color: white; padding: 10px; border-radius: 5px; margin-bottom: 15px; text-align: center; font-size: 13px; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header-box">
            <a href="/logout" class="logout-btn">خروج</a>
            {% if current_user.role == 'admin' %}
            <a href="/admin/users" class="admin-btn">إدارة المستخدمين</a>
            {% endif %}
            <h1>معمل القلعة للتجهيزات والخياطة</h1>
            <p style="color: #f1c40f; font-size: 13px; margin: 0;">النظام المحاسبي وأرشيف السندات الشامل</p>
            <p style="color: #d4af37; font-size: 12px; margin-top: 5px;">📞 للتواصل: 780922509 - 772865618 | المستخدم: {{ current_user.username }} ({{ current_user.role }})</p>
        </div>

        {% with messages = get_flashed_messages() %}
            {% if messages %}
                {% for message in messages %}
                    <div class="alert">{{ message }}</div>
                {% endfor %}
            {% endif %}
        {% endwith %}

        <h2>📊 جدول كشف حسابات الزبائن والجهات المعتمد</h2>
        <div class="table-responsive">
            <table>
                <thead>
                    <tr>
                        <th>اسم الزبون / الطرف</th>
                        <th>عدد الطلبات / المعاملات</th>
                        <th>إجمالي المشتريات / المستحقات</th>
                        <th>إجمالي المدفوعات</th>
                        <th>المتبقي (الصافي)</th>
                    </tr>
                </thead>
                <tbody>
                    {% for name, data in ledger.items() %}
                    <tr>
                        <td><b>{{ name }}</b></td>
                        <td>{{ data.count }}</td>
                        <td>{{ data.total }} د.ي</td>
                        <td>{{ data.paid }} د.ي</td>
                        <td style="color: {% if data.remaining > 0 %}#e74c3c{% else %}#2ecc71{% endif %}; font-weight: bold;">
                            {{ data.remaining }} د.ي
                        </td>
                    </tr>
                    {% else %}
                    <tr><td colspan="5" style="color: #aaa; padding: 15px;">لا توجد حسابات مسجلة بعد.</td></tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>

        <div class="dashboard" style="margin-top: 25px;">
            <div class="card"><h3>إجمالي المبيعات</h3><p>{{ total_sales }} د.ي</p></div>
            <div class="card"><h3>مشتريات الأقمشة</h3><p>{{ total_fabrics }} د.ي</p></div>
            <div class="card"><h3>إجمالي شقاء العمال</h3><p>{{ total_workers }} د.ي</p></div>
            <div class="card"><h3>صافي الأرباح</h3><p style="color: #2ecc71;">{{ net_profit }} د.ي</p></div>
        </div>

        <div class="actions-panel">
            <h3 style="color: #d4af37; margin-top: 0; font-size: 15px;">قسم السندات والطباعة الرسمية</h3>
            <a href="/create_receipt">📄 إصدار وطباعة سند فردي</a>
            <a href="/print_eight_receipts" target="_blank">🖨️ طباعة 8 سندات مرتبة</a>
            <a href="/share_report" target="_blank" class="whatsapp-btn">📤 مشاركة السجل والحسابات عبر واتساب</a>
        </div>

        <h2>سجل أرشيف السندات المحفوظة</h2>
        <div class="table-responsive">
            <table>
                <thead>
                    <tr>
                        <th>رقم السند</th>
                        <th>نوع السند</th>
                        <th>اسم الطرف</th>
                        <th>التاريخ والوقت</th>
                        <th>إجراءات</th>
                    </tr>
                </thead>
                <tbody>
                    {% for r in receipts %}
                    <tr>
                        <td><b>#{{ r.id }}</b></td>
                        <td>{{ r.receipt_type }}</td>
                        <td>{{ r.party_name }}</td>
                        <td><small>{{ r.date }}</small></td>
                        <td>
                            <a href="/receipt/{{ r.id }}" class="btn-view">عرض وطباعة</a>
                            {% if current_user.role == 'admin' %}
                            <form method="POST" action="/delete_receipt/{{ r.id }}" style="display:inline;" onsubmit="return confirm('حذف هذا السند؟');">
                                <button type="submit" class="btn-del">حذف</button>
                            </form>
                            {% endif %}
                        </td>
                    </tr>
                    {% else %}
                    <tr><td colspan="5" style="color: #aaa; padding: 15px;">لا توجد سندات في الأرشيف.</td></tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>

        {% if current_user.role == 'admin' %}
        <h2>تسجيل طلب خياطة جديد (للمدير فقط)</h2>
        <form method="POST" action="/add_order" class="data-form">
            <div><label>اسم الزبون:</label><input type="text" name="name" required></div>
            <div><label>رقم الهاتف:</label><input type="text" name="phone" required></div>
            <div><label>نوع التجهيز / الخياطة:</label><input type="text" name="item_type" required></div>
            <div><label>حالة الطلب:</label><select name="status"><option value="قيد التجهيز">قيد التجهيز</option><option value="جاهز">جاهز للتسليم</option></select></div>
            <div><label>الطول:</label><input type="number" step="0.5" name="length"></div>
            <div><label>الكتف:</label><input type="number" step="0.5" name="shoulder"></div>
            <div><label>الصدر:</label><input type="number" step="0.5" name="chest"></div>
            <div><label>الكم:</label><input type="number" step="0.5" name="sleeve"></div>
            <div><label>السعر الإجمالي:</label><input type="number" step="0.01" name="total_price" required></div>
            <div><label>المبلغ المدفوع (العربون):</label><input type="number" step="0.01" name="paid_amount" required></div>
            <div class="full-width"><label>أجر العامل من الطلب (شقاء العامل):</label><input type="number" step="0.01" name="worker_wage" required></div>
            <div class="full-width"><label>ملاحظات:</label><textarea name="notes" rows="2"></textarea></div>
            <button type="submit" class="submit-btn">حفظ الطلب</button>
        </form>

        <h2>تسجيل شقاء عامل مستقل (للمدير فقط)</h2>
        <form method="POST" action="/add_worker_wage" class="data-form">
            <div><label>اسم العامل:</label><input type="text" name="worker_name" required></div>
            <div><label>مبلغ الشقاء:</label><input type="number" step="0.01" name="amount" required></div>
            <div class="full-width"><label>ملاحظات / البيان:</label><input type="text" name="notes" placeholder="ملاحظات أو تفاصيل الشقاء"></div>
            <button type="submit" class="submit-btn">حفظ أجر العامل</button>
        </form>

        <h2>تسجيل مشتريات الأقمشة (للمدير فقط)</h2>
        <form method="POST" action="/add_fabric" class="data-form">
            <div><label>نوع القماش:</label><input type="text" name="fabric_name" required></div>
            <div><label>اسم المورد:</label><input type="text" name="supplier"></div>
            <div class="full-width"><label>التكلفة:</label><input type="number" step="0.01" name="cost" required></div>
            <button type="submit" class="submit-btn">حفظ فاتورة القماش</button>
        </form>
        {% endif %}

        <h2>سجل أجور شقاء العمال المستقلة</h2>
        <div class="table-responsive">
            <table>
                <thead>
                    <tr>
                        <th>اسم العامل</th>
                        <th>المبلغ</th>
                        <th>ملاحظات</th>
                        <th>التاريخ</th>
                        <th>إجراءات</th>
                    </tr>
                </thead>
                <tbody>
                    {% for w in worker_wages %}
                    <tr>
                        <td><b>{{ w.worker_name }}</b></td>
                        <td style="color: #f39c12;">{{ w.amount }} د.ي</td>
                        <td>{{ w.notes or '-' }}</td>
                        <td><small>{{ w.date.strftime('%Y-%m-%d') }}</small></td>
                        <td>
                            {% if current_user.role == 'admin' %}
                            <form method="POST" action="/delete_worker_wage/{{ w.id }}" onsubmit="return confirm('حذف هذا السجل؟');">
                                <button type="submit" class="btn-del">حذف</button>
                            </form>
                            {% else %}
                            <span style="color: #777;">عرض فقط</span>
                            {% endif %}
                        </td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>

        <h2>سجل طلبات الزبائن والحسابات</h2>
        <div class="table-responsive">
            <table>
                <thead>
                    <tr>
                        <th>الزبون</th>
                        <th>نوع الخياطة</th>
                        <th>القياسات</th>
                        <th>الإجمالي</th>
                        <th>المدفوع</th>
                        <th>المتبقي</th>
                        <th>شقاء العامل</th>
                        <th>الحالة</th>
                        <th>إجراءات</th>
                    </tr>
                </thead>
                <tbody>
                    {% for order in orders %}
                    <tr>
                        <td><b>{{ order.name }}</b><br><small>{{ order.phone }}</small></td>
                        <td>{{ order.item_type }}</td>
                        <td><small>ط:{{ order.length }} | ك:{{ order.shoulder }}<br>ص:{{ order.chest }} | كم:{{ order.sleeve }}</small></td>
                        <td>{{ order.total_price }}</td>
                        <td>{{ order.paid_amount }}</td>
                        <td style="color: {% if (order.total_price - order.paid_amount) > 0 %}#e74c3c{% else %}#2ecc71{% endif %}; font-weight: bold;">
                            {{ order.total_price - order.paid_amount }}
                        </td>
                        <td style="color: #f39c12;">{{ order.worker_wage }}</td>
                        <td><span class="badge {% if order.status == 'جاهز' %}ready{% else %}pending{% endif %}">{{ order.status }}</span></td>
                        <td>
                            {% if current_user.role == 'admin' %}
                            <form method="POST" action="/delete_order/{{ order.id }}" onsubmit="return confirm('حذف هذا الطلب؟');">
                                <button type="submit" class="btn-del">حذف</button>
                            </form>
                            {% else %}
                            <span style="color: #777;">عرض فقط</span>
                            {% endif %}
                        </td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>

        <h2>سجل مشتريات الأقمشة</h2>
        <div class="table-responsive">
            <table>
                <thead>
                    <tr>
                        <th>نوع القماش</th>
                        <th>المورد</th>
                        <th>التكلفة</th>
                        <th>التاريخ</th>
                        <th>إجراءات</th>
                    </tr>
                </thead>
                <tbody>
                    {% for f in fabrics %}
                    <tr>
                        <td><b>{{ f.fabric_name }}</b></td>
                        <td>{{ f.supplier }}</td>
                        <td style="color: #e74c3c;">{{ f.cost }}</td>
                        <td><small>{{ f.date.strftime('%Y-%m-%d') }}</small></td>
                        <td>
                            {% if current_user.role == 'admin' %}
                            <form method="POST" action="/delete_fabric/{{ f.id }}" onsubmit="return confirm('حذف فاتورة القماش؟');">
                                <button type="submit" class="btn-del">حذف</button>
                            </form>
                            {% else %}
                            <span style="color: #777;">عرض فقط</span>
                            {% endif %}
                        </td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
    </div>
</body>
</html>
"""

ADMIN_USERS_TEMPLATE = """
<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
    <meta charset="UTF-8">
    <title>إدارة المستخدمين - معمل القلعة</title>
    <style>
        body { font-family: Tahoma, sans-serif; background: #121212; color: #fff; padding: 20px; }
        .container { max-width: 600px; margin: auto; background: #1e1e1e; padding: 20px; border-radius: 8px; border: 1px solid #d4af37; }
        h2 { color: #d4af37; text-align: center; }
        input, select { width: 100%; padding: 10px; margin: 8px 0; background: #121212; border: 1px solid #555; color: #fff; border-radius: 4px; box-sizing: border-box; }
        button { background: #d4af37; color: #121212; font-weight: bold; padding: 10px; border: none; width: 100%; border-radius: 4px; cursor: pointer; margin-top: 10px; }
        table { width: 100%; border-collapse: collapse; margin-top: 20px; font-size: 13px; }
        th, td { border: 1px solid #444; padding: 8px; text-align: center; }
        th { background: #d4af37; color: #121212; }
        .back { display: inline-block; margin-bottom: 15px; color: #d4af37; text-decoration: none; }
        .btn-del { background: #c0392b; color: white; padding: 4px 8px; border: none; border-radius: 3px; cursor: pointer; }
    </style>
</head>
<body>
    <div class="container">
        <a href="/" class="back">← العودة للرئيسية</a>
        <h2>إدارة المستخدمين والصلاحيات</h2>
        <form method="POST">
            <label>اسم المستخدم:</label><input type="text" name="username" required>
            <label>كلمة المرور:</label><input type="password" name="password" required>
            <label>الصلاحية:</label>
            <select name="role">
                <option value="user">مستخدم عادي (عرض فقط)</option>
                <option value="admin">مدير (صلاحيات كاملة وحذف وإضافة)</option>
            </select>
            <button type="submit">إضافة المستخدم</button>
        </form>
        <table>
            <thead><tr><th>المعرف</th><th>اسم المستخدم</th><th>الصلاحية</th><th>إجراء</th></tr></thead>
            <tbody>
                {% for u in users %}
                <tr>
                    <td>{{ u.id }}</td>
                    <td>{{ u.username }}</td>
                    <td>{{ u.role }}</td>
                    <td>
                        {% if u.id != current_user.id %}
                        <form method="POST" action="/admin/users/delete/{{ u.id }}" style="margin:0;">
                            <button type="submit" class="btn-del" onclick="return confirm('حذف هذا المستخدم؟')">حذف</button>
                        </form>
                        {% else %}<span>حسابك الحالي</span>{% endif %}
                    </td>
                </tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
</body>
</html>
"""

CREATE_RECEIPT_TEMPLATE = """
<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
    <meta charset="UTF-8">
    <title>إصدار وطباعة سند - معمل القلعة</title>
    <style>
        body { font-family: Tahoma, sans-serif; background: #121212; padding: 15px; color: #e0e0e0; }
        .container { max-width: 800px; margin: auto; background: #1e1e1e; padding: 20px; border-radius: 10px; border: 1px solid #d4af37; }
        h2 { color: #d4af37; text-align: center; border-bottom: 2px solid #d4af37; padding-bottom: 10px; }
        label { font-weight: bold; color: #d4af37; font-size: 13px; display: block; margin-bottom: 5px; }
        input, select, textarea { width: 100%; padding: 9px; background: #121212; border: 1px solid #555; color: #fff; border-radius: 5px; box-sizing: border-box; margin-bottom: 10px; font-size: 13px; }
        .row { display: flex; gap: 8px; flex-wrap: wrap; }
        .col { flex: 1; min-width: 180px; }
        .item-row { display: flex; gap: 8px; margin-bottom: 10px; align-items: center; background: #252525; padding: 10px; border-radius: 6px; border: 1px solid #444; }
        button { background: #d4af37; color: #121212; font-weight: bold; border: none; padding: 12px; border-radius: 5px; cursor: pointer; width: 100%; }
        .btn-secondary { background: #555; color: white; margin-bottom: 15px; }
        .btn-danger { background: #c0392b; color: white; width: 38px; height: 38px; padding: 0; margin-bottom: 0; border-radius: 4px; cursor: pointer; font-weight: bold; }
        .back-link { color: #d4af37; text-decoration: none; display: inline-block; margin-bottom: 15px; }
    </style>
</head>
<body>
    <div class="container">
        <a href="/" class="back-link">← العودة للرئيسية</a>
        <h2>إصدار سند استلام / تسليم رسمي</h2>
        <form method="POST">
            <div class="row">
                <div class="col"><label>نوع السند:</label><select name="receipt_type"><option value="سند استلام من مشتري">سند استلام من مشتري</option><option value="سند تسليم لبايع">سند تسليم لبايع</option></select></div>
                <div class="col"><label>اسم الطرف (الزبون / البايع):</label><input type="text" name="party_name" required></div>
            </div>
            <div id="items-container">
                <div class="item-row">
                    <div style="flex: 2;"><input type="text" name="item_name[]" placeholder="اسم الصنف" required></div>
                    <div style="flex: 1;"><input type="number" step="any" name="quantity[]" placeholder="العدد" required></div>
                    <div style="flex: 1;"><input type="number" step="0.01" name="item_price[]" placeholder="السعر الإجمالي" required></div>
                    <div style="flex: 1;"><input type="number" step="0.01" name="paid_amount[]" placeholder="المبلغ المدفوع" required></div>
                    <div style="flex: 1;"><input type="text" name="size[]" placeholder="الحجم"></div>
                    <div><button type="button" class="btn-danger" onclick="this.closest('.item-row').remove()">X</button></div>
                </div>
            </div>
            <button type="button" class="btn-secondary" onclick="addItemRow()">+ إضافة صنف آخر</button>
            <label>ملاحظات:</label><textarea name="notes" rows="2"></textarea>
            <button type="submit">حفظ وإصدار السند</button>
        </form>
    </div>
    <script>
        function addItemRow() {
            const container = document.getElementById('items-container');
            const newRow = container.children[0].cloneNode(true);
            newRow.querySelectorAll('input').forEach(i => i.value = '');
            container.appendChild(newRow);
        }
    </script>
</body>
</html>
"""

VIEW_RECEIPT_TEMPLATE = """
<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
    <meta charset="UTF-8"><title>سند رقم #{{ receipt.id }}</title>
    <style>
        body { font-family: Tahoma, sans-serif; background: #fff; color: #000; padding: 15px; }
        .receipt-box { max-width: 750px; margin: auto; padding: 25px; border: 2px solid #333; border-radius: 8px; }
        .text-center { text-align: center; }
        .header h3 { margin: 0; color: #b8860b; }
        table { width: 100%; border-collapse: collapse; margin: 20px 0; }
        th, td { border: 1px solid #333; padding: 8px; text-align: center; font-size: 13px; }
        th { background: #f2f2f2; }
        .no-print { text-align: center; margin-top: 25px; display: flex; gap: 8px; justify-content: center; }
        .btn { padding: 10px 15px; background: #b8860b; color: white; border: none; border-radius: 5px; text-decoration: none; font-weight: bold; }
        @media print { .no-print { display: none; } }
    </style>
</head>
<body>
    <div class="receipt-box">
        <div class="text-center header">
            <h3>معمل القلعة لكافة أنواع الخياطة والتجهيزات</h3>
            <h5>{{ receipt.receipt_type }}</h5>
            <p style="font-size: 12px; font-weight: bold;">هواتف: 780922509 - 772865618</p>
            <hr>
        </div>
        <div style="display: flex; justify-content: space-between; font-weight: bold;">
            <div>رقم السند: #{{ receipt.id }}</div><div>التاريخ: {{ receipt.date }}</div>
        </div>
        <p style="margin-top: 15px; font-size: 14px;"><strong>اسم الطرف:</strong> {{ receipt.party_name }}</p>
        <table>
            <thead>
                <tr>
                    <th>م</th>
                    <th>الصنف</th>
                    <th>العدد</th>
                    <th>السعر الإجمالي</th>
                    <th>المبلغ المدفوع</th>
                    <th>الحجم</th>
                </tr>
            </thead>
            <tbody>
                {% for item in receipt.items %}
                <tr>
                    <td>{{ loop.index }}</td>
                    <td>{{ item.item_name }}</td>
                    <td>{{ item.quantity }}</td>
                    <td>{{ item.price }} د.ي</td>
                    <td>{{ item.paid }} د.ي</td>
                    <td>{{ item.size or '-' }}</td>
                </tr>
                {% endfor %}
            </tbody>
        </table>
        {% if receipt.notes %}<p><strong>ملاحظات:</strong> {{ receipt.notes }}</p>{% endif %}
    </div>
    <div class="no-print">
        <button onclick="window.print()" class="btn">🖨️ طباعة</button>
        <a href="/" class="btn" style="background: #27ae60;">الرئيسية</a>
    </div>
</body>
</html>
"""

PRINT_EIGHT_TEMPLATE = """
<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
    <meta charset="UTF-8">
    <title>طباعة 8 سندات مرتبة - معمل القلعة</title>
    <style>
        body { background-color: #fff; font-family: Tahoma, sans-serif; margin: 0; padding: 0; }
        .grid-container {
            display: grid; grid-template-columns: repeat(2, 1fr); grid-template-rows: repeat(4, 1fr);
            gap: 2px; height: 96vh; box-sizing: border-box; padding: 1px;
        }
        .mini-receipt {
            border: 1px dashed #000; padding: 2px 4px; background-color: #fff;
            background-image: url("{{ url_for('static', filename='logo.jpg') }}");
            background-repeat: no-repeat; background-position: center; background-size: 45% auto;
            position: relative; border-radius: 2px; box-sizing: border-box; page-break-inside: avoid;
            display: flex; flex-direction: column; justify-content: space-between; height: 100%;
            -webkit-print-color-adjust: exact; print-color-adjust: exact;
        }
        .mini-receipt::before {
            content: ""; position: absolute; top: 0; left: 0; right: 0; bottom: 0;
            background-color: rgba(255, 255, 255, 0.93); pointer-events: none; z-index: 1;
            -webkit-print-color-adjust: exact; print-color-adjust: exact;
        }
        .mini-receipt > * { position: relative; z-index: 2; }
        .mini-receipt h6 { font-size: 8.5px; font-weight: bold; margin: 0; text-align: center; color: #b8860b; }
        .mini-receipt .phones-mini { font-size: 5.5px; text-align: center; color: #333; margin-bottom: 1px; font-weight: bold; }
        .mini-receipt .sub-title { font-size: 6px; text-align: center; color: #555; margin-bottom: 1px; display: flex; justify-content: space-between; padding: 0 4px; }
        .info-line { display: flex; justify-content: space-between; font-size: 6px; margin-bottom: 1px; }
        .mini-table { width: 100%; border-collapse: collapse; margin-bottom: 1px; }
        .mini-table th, .mini-table td { border: 1px solid #000; padding: 1px; font-size: 6px; text-align: center; background-color: rgba(255,255,255,0.8); }
        .mini-table th { background: rgba(238,238,238,0.9); }
        .mini-footer { display: flex; justify-content: space-between; font-size: 6px; margin-top: 1px; }
        .no-print { text-align: center; margin: 8px 0; }
        .print-btn { padding: 6px 15px; background: #b8860b; color: white; border: none; border-radius: 4px; font-weight: bold; cursor: pointer; font-size: 13px; }
        .settings-bar { margin-bottom: 5px; font-size: 12px; font-weight: bold; }
        .settings-bar input { width: 70px; text-align: center; padding: 2px; }
        @media print {
            .no-print { display: none !important; }
            body { padding: 0; margin: 0; }
            .grid-container { height: 100vh; gap: 1px; padding: 0; }
            .mini-receipt { border: 1px solid #000; padding: 2px 3px; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
        }
    </style>
</head>
<body>
    <div class="no-print">
        <form method="GET" action="/print_eight_receipts" class="settings-bar">
            <span>رقم السند الأول في الورقة: </span>
            <input type="number" name="start" value="{{ start_no }}">
            <button type="submit" style="padding: 2px 8px; background: #333; color: #fff; border: none; border-radius: 3px;">تحديث الأرقام</button>
        </form>
        <button onclick="window.print()" class="print-btn">🖨️ طباعة الورقة الآن (54 سندات مرتبة)</button>
    </div>
    <div class="grid-container">
        <script>
            let startReceiptNo = {{ start_no }};
            for (let i = 0; i < 8; i++) {
                let currentNo = startReceiptNo + i;
                document.write(`
                    <div class="mini-receipt">
                        <div>
                            <h6>معمل القلعة للتجهيزات</h6>
                            <div class="phones-mini">تواصل: 780922509 - 772865618</div>
                            <div class="sub-title">
                                <span>سند استلام / تسليم</span>
                                <span style="color: #000; font-weight: bold;">رقم السند: #${currentNo}</span>
                            </div>
                            <div class="info-line">
                                <span><strong>الطرف:</strong> ..............................</span>
                                <span><strong>التاريخ:</strong> ../../202</span>
                            </div>
                            <table class="mini-table">
                               <thead>
                                    <tr>
                                        <th>الصنف</th>
                                        <th>العدد</th>
                                        <th>السعر</th>
                                        <th>المدفوع</th>
                                        <th>الحجم</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    <tr><td>&nbsp;</td><td></td><td></td><td></td><td></td></tr>
                                    <tr><td>&nbsp;</td><td></td><td></td><td></td><td></td></tr>
                                </tbody>
                            </table>
                        </div>
                        <div class="mini-footer">
                            <span>توقيع المسلِم: ..........</span>
                            <span>توقيع المستلِم: ..........</span>
                        </div>
                    </div>
                `);
            }
        </script>
    </div>
</body>
</html>
"""

@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        u = request.form['username']
        p = request.form['password']
        user = User.query.filter_by(username=u).first()
        if user and check_password_hash(user.password, p):
            login_user(user)
            return redirect(url_for('index'))
        elif u == 'nasser1212' and p == 'NasserAL12':
            new_admin = User(username='nasser1212', password=generate_password_hash('NasserAL12'), role='admin')
            db.session.add(new_admin)
            db.session.commit()
            login_user(new_admin)
            return redirect(url_for('index'))
        else:
            error = 'خطأ في اسم المستخدم أو كلمة المرور!'
    return render_template_string(LOGIN_TEMPLATE, error=error)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/')
@login_required
def index():
    orders = CustomerOrder.query.all()
    fabrics = FabricPurchase.query.all()
    worker_wages = WorkerWage.query.order_by(WorkerWage.id.desc()).all()
    receipts = Receipt.query.order_by(Receipt.id.desc()).all()

    total_sales = sum(o.total_price for o in orders)
    total_fabrics = sum(f.cost for f in fabrics)
    
    # حساب إجمالي شقاء العمال (من الطلبات + الأجور المستقلة المسجلة)
    total_workers = sum(o.worker_wage for o in orders) + sum(w.amount for w in worker_wages)

    for r in receipts:
        for item in r.items:
            total_sales += (item.price or 0.0)

    net_profit = total_sales - (total_fabrics + total_workers)

    ledger = {}
    for o in orders:
        name = o.name.strip()
        if name not in ledger:
            ledger[name] = {'count': 0, 'total': 0.0, 'paid': 0.0, 'remaining': 0.0}
        ledger[name]['count'] += 1
        ledger[name]['total'] += o.total_price
        ledger[name]['paid'] += o.paid_amount
        ledger[name]['remaining'] += (o.total_price - o.paid_amount)

    for r in receipts:
        if r.party_name:
            p_name = r.party_name.strip()
            if p_name not in ledger:
                ledger[p_name] = {'count': 0, 'total': 0.0, 'paid': 0.0, 'remaining': 0.0}
            ledger[p_name]['count'] += 1
            for item in r.items:
                ledger[p_name]['total'] += (item.price or 0.0)
                ledger[p_name]['paid'] += (item.paid or 0.0)
                ledger[p_name]['remaining'] += ((item.price or 0.0) - (item.paid or 0.0))

    return render_template_string(
        APP_TEMPLATE,
        orders=orders,
        fabrics=fabrics,
        worker_wages=worker_wages,
        receipts=receipts,
        total_sales=total_sales,
        total_workers=total_workers,
        total_fabrics=total_fabrics,
        net_profit=net_profit,
        ledger=ledger
    )

@app.route('/share_report')
@login_required
def share_report():
    orders = CustomerOrder.query.all()
    fabrics = FabricPurchase.query.all()
    worker_wages = WorkerWage.query.all()
    receipts = Receipt.query.all()
    
    total_sales = sum(o.total_price for o in orders)
    for r in receipts:
        for item in r.items:
            total_sales += (item.price or 0.0)

    total_workers = sum(o.worker_wage for o in orders) + sum(w.amount for w in worker_wages)
    total_fabrics = sum(f.cost for f in fabrics)
    net_profit = total_sales - (total_fabrics + total_workers)

    report_text = f"📊 *تقرير معمل القلعة المالي والشامل*\n\n" \
                  f"💰 إجمالي المبيعات: {total_sales} د.ي\n" \
                  f"🧶 مشتريات الأقمشة: {total_fabrics} د.ي\n" \
                  f"🛠️ إجمالي شقاء العمال: {total_workers} د.ي\n" \
                  f"📈 صافي الأرباح: {net_profit} د.ي\n" \
                  f"📝 عدد الطلبات المسجلة: {len(orders)}\n\n" \
                  f"📞 للتواصل: 780922509 - 772865618"

    encoded_text = urllib.parse.quote(report_text)
    whatsapp_url = f"https://api.whatsapp.com/send?text={encoded_text}"
    return redirect(whatsapp_url)

@app.route('/admin/users', methods=['GET', 'POST'])
@login_required
@admin_required
def manage_users():
    if request.method == 'POST':
        uname = request.form.get('username')
        upass = request.form.get('password')
        urole = request.form.get('role', 'user')
        if User.query.filter_by(username=uname).first():
            flash('اسم المستخدم موجود مسبقاً!')
        else:
            db.session.add(User(username=uname, password=generate_password_hash(upass), role=urole))
            db.session.commit()
            flash('تمت إضافة المستخدم بنجاح.')
    users = User.query.all()
    return render_template_string(ADMIN_USERS_TEMPLATE, users=users)

@app.route('/admin/users/delete/<int:user_id>', methods=['POST'])
@login_required
@admin_required
def delete_user(user_id):
    u = User.query.get_or_404(user_id)
    if u.id != current_user.id:
        db.session.delete(u)
        db.session.commit()
        flash('تم حذف المستخدم.')
    return redirect(url_for('manage_users'))

@app.route('/add_order', methods=['POST'])
@login_required
@admin_required
def add_order():
    db.session.add(CustomerOrder(
        name=request.form['name'],
        phone=request.form['phone'],
        item_type=request.form['item_type'],
        length=float(request.form['length'] or 0),
        shoulder=float(request.form['shoulder'] or 0),
        chest=float(request.form['chest'] or 0),
        sleeve=float(request.form['sleeve'] or 0),
        notes=request.form['notes'],
        total_price=float(request.form['total_price']),
        paid_amount=float(request.form['paid_amount']),
        worker_wage=float(request.form['worker_wage'] or 0),
        status=request.form['status']
    ))
    db.session.commit()
    flash('تم حفظ طلب الخياطة بنجاح.')
    return redirect(url_for('index'))

@app.route('/delete_order/<int:id>', methods=['POST'])
@login_required
@admin_required
def delete_order(id):
    db.session.delete(CustomerOrder.query.get_or_404(id))
    db.session.commit()
    flash('تم حذف طلب الخياطة بنجاح.')
    return redirect(url_for('index'))

@app.route('/add_worker_wage', methods=['POST'])
@login_required
@admin_required
def add_worker_wage():
    db.session.add(WorkerWage(
        worker_name=request.form['worker_name'],
        amount=float(request.form['amount']),
        notes=request.form['notes']
    ))
    db.session.commit()
    flash('تم حفظ أجر العامل بنجاح.')
    return redirect(url_for('index'))

@app.route('/delete_worker_wage/<int:id>', methods=['POST'])
@login_required
@admin_required
def delete_worker_wage(id):
    db.session.delete(WorkerWage.query.get_or_404(id))
    db.session.commit()
    flash('تم حذف أجر العامل بنجاح.')
    return redirect(url_for('index'))

@app.route('/add_fabric', methods=['POST'])
@login_required
@admin_required
def add_fabric():
    db.session.add(FabricPurchase(
        fabric_name=request.form['fabric_name'],
        supplier=request.form['supplier'],
        cost=float(request.form['cost'])
    ))
    db.session.commit()
    flash('تم حفظ فاتورة القماش بنجاح.')
    return redirect(url_for('index'))

@app.route('/delete_fabric/<int:id>', methods=['POST'])
@login_required
@admin_required
def delete_fabric(id):
    db.session.delete(FabricPurchase.query.get_or_404(id))
    db.session.commit()
    flash('تم حذف فاتورة القماش.')
    return redirect(url_for('index'))

@app.route('/create_receipt', methods=['GET', 'POST'])
@login_required
def create_receipt():
    if request.method == 'POST':
        rec = Receipt(receipt_type=request.form.get('receipt_type'), party_name=request.form.get('party_name'), notes=request.form.get('notes'))
        db.session.add(rec)
        db.session.commit()
        
        names = request.form.getlist('item_name[]')
        qtys = request.form.getlist('quantity[]')
        prices = request.form.getlist('item_price[]')
        paids = request.form.getlist('paid_amount[]')
        sizes = request.form.getlist('size[]')
        
        for i in range(len(names)):
            if names[i].strip():
                db.session.add(ReceiptItem(
                    receipt_id=rec.id,
                    item_name=names[i],
                    quantity=float(qtys[i] or 0),
                    price=float(prices[i] or 0),
                    paid=float(paids[i] or 0),
                    size=sizes[i]
                ))
        db.session.commit()
        return redirect(url_for('view_receipt', id=rec.id))
    return render_template_string(CREATE_RECEIPT_TEMPLATE)

@app.route('/delete_receipt/<int:id>', methods=['POST'])
@login_required
@admin_required
def delete_receipt(id):
    db.session.delete(Receipt.query.get_or_404(id))
    db.session.commit()
    flash('تم حذف السند بنجاح.')
    return redirect(url_for('index'))

@app.route('/receipt/<int:id>')
@login_required
def view_receipt(id):
    return render_template_string(VIEW_RECEIPT_TEMPLATE, receipt=Receipt.query.get_or_404(id))

@app.route('/print_eight_receipts')
@login_required
def print_eight_receipts():
    return render_template_string(PRINT_EIGHT_TEMPLATE, start_no=request.args.get('start', 1, type=int))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5003, debug=True)

