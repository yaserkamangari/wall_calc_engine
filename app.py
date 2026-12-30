

from flask import Flask,render_template,request,redirect,url_for
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from models import *
from pdf_report import build_pdf
from wall_calc_engine import calculate, WallInputs, draw_retaining_wall


app = Flask('__name__')
app.debug = True
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///main.db'
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config['SECRET_KEY'] = "Y254sdf45dfg654xcbfg"

db.init_app(app)
login_manager = LoginManager()
login_manager.init_app(app)
setattr(login_manager, "login_view", "login")

with app.app_context():
    db.create_all()

@login_manager.user_loader
def load_user(user_id):
    return Users.query.get(int(user_id))
    
@app.route('/')
@app.route('/index')
def index():
    return render_template('index.html')

@app.route('/data1')
def data1():
    if current_user.is_authenticated:
        u_name = str(current_user.username)
    else:
        u_name = 'guest'
    return render_template('data1.html', u_name=u_name)

@app.route("/login")
def login():
    return render_template("login.html")

@app.route('/admin')
@login_required
def admin_index():
    u_name = current_user.username
    return render_template('index.html', u_name=u_name)


@app.route('/register')
def admin_register():
    return render_template('register.html')

@app.route('/register_user', methods=['POST'])
def register_user():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        email = username+'@b.com'

        if Users.query.filter_by(username=username).first():
            return "Invalid UserName !!"
    
        hashed_password = generate_password_hash(password, method="pbkdf2:sha256")
        new_user = Users(username=username, password=hashed_password,email=email) # type: ignore
        db.session.add(new_user)
        db.session.commit()

    return redirect(url_for('login'))

@app.route('/login_u', methods=['POST'])
def login_u():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = Users.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for('data1', u_name=str(current_user.username)))
        else:
            return "Invalid UserName or Password !!"
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/result', methods =["POST"])

def result():
    if current_user.is_authenticated:
        u_name = str(current_user.username)
    else:
        u_name = 'guest'
    if request.method == 'POST':
        inp = WallInputs(
            h1 = float(request.form['h1']),
            h2 = float(request.form['h2']),
            h3 = float(request.form['h3']),
            h4 = float(request.form['h4']),
            t1 = float(request.form['t1']),
            t2 = float(request.form['t2']),
            t3 = float(request.form['t3']),
            b1 = float(request.form['b1']),
            b2 = float(request.form['b2']),
            b3 = float(request.form['b3']),
            Phi_Backfill = float(request.form['backfill_phi']),
            gamma_backfill = float(request.form['backfill_gamma']),
            Alfa = float(request.form['backfill_alpha']),
            delta = float(request.form['wall_friction']),
            Phi_Soil = float(request.form['foundation_phi']),
            Su_Soil = float(request.form['foundation_su']),
            gamma_soil = float(request.form['foundation_gamma']),
            qu = float(request.form['foundation_qu']),
            Hpassive = float(request.form['hpassive']),
            gamma_body = float(request.form['concrete_gamma']),
            Ax = float(request.form['seismic_ax']),
            kv = 0,
            psi = 0,
            soilType = int(request.form['foundation']),
            CsoilType = int(request.form['Bfoundation']),
        )

        last_results = calculate(inp, filename='static/results/Result_' + u_name + '.txt')
        written = build_pdf(last_results, filename='static/results/Result_' + u_name + '.pdf')
        draw_retaining_wall(
                    inp.h1, inp.h2, inp.h3, inp.h4,
                    inp.b1, inp.b2, inp.b3,
                    inp.t1, inp.t2, inp.t3,
                    filename='static/results/wall_profile_' + u_name + '.dxf'
                )
        html_result = str(last_results).replace(',', '\n').replace('{', '\n').replace('}', '\n').replace("'", "").replace('\\n', '\n')
        return render_template('_result1.html', result=html_result,written=written, u_name=u_name,cal=True)
    else:
        return render_template('data1.html', u_name=u_name,cal=False)

if __name__ == '__main__':
    app.run()