from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import os   


app = Flask(__name__)

app.config['SECRET_KEY'] =  'raafeldev_super_secreto'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///banco.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app) 
login_manager.login_view = 'login'

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key = True)
    username = db.Column(db.String(150), unique =True, nullable=False)
    password = db.Column(db.String(150), nullable=False)
    renda_fixa = db.Column(db.Float, default=0.0)
    gastos = db.relationship('Gasto', backref='dono', lazy=True)

class Gasto(db.Model):
    id= db.Column(db.Integer, primary_key = True)
    descricao = db.Column(db.String(150), nullable=False)
    valor = db.Column(db.Float, nullable=False)
    categoria = db.Column(db.String(50), nullable=False)
    mes = db.Column(db.String(7), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@app.route('/cadastro', methods=['GET', 'POST'])
def cadastro():
    if request.method == 'POST':
            username = request.form.get('username')
            password = request.form.get('password')

            user_exists = User.query.filter_by(username=username).first()
            if user_exists:
                flash('Esse usuario ja existe, tente outro')
                return redirect(url_for('cadastro'))
            
            senha_criptografada = generate_password_hash(password)
            novo_user = User(username=username, password=senha_criptografada)

            db.session.add(novo_user)
            db.session.commit()

            return redirect(url_for('login'))
    
    return render_template('cadastro.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for('index'))
        else:
            flash('Usuario ou senha incorretos.')

    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/', methods=['GET', 'POST'])
@login_required
def index():
    mes_atual = datetime.now().strftime('%Y-%m')
    mes_selecionado = request.args.get('mes', mes_atual)

    if request.method == 'POST':
        if 'renda' in request.form:
            current_user.renda_fixa = float(request.form.get('renda'))
            db.session.commit()
        elif 'descricao' in request.form:
            novo_gasto = Gasto(
                descricao=request.form.get('descricao'),
                valor=float(request.form.get('valor')),
                categoria=request.form.get('categoria'),
                mes=request.form.get('mes'),
                user_id=current_user.id 
            )

            db.session.add(novo_gasto)
            db.session.commit()
            mes_selecionado = request.form.get('mes')

    gastos_do_mes = Gasto.query.filter_by(user_id=current_user.id, mes=mes_selecionado).all()

    resumo_categorias = {}
    total_gasto = 0.0

    for gasto in gastos_do_mes:
        cat = gasto.categoria
        resumo_categorias[cat] = resumo_categorias.get(cat, 0) + gasto.valor
        total_gasto += gasto.valor

    saldo = current_user.renda_fixa - total_gasto

    if current_user.renda_fixa == 0:
        dica = "Por favor, insira sua renda fixa no painel superior."
    elif saldo < 0:
        dica = f"Atenção: Seu saldo de {mes_selecionado} está negativo!"
    elif saldo == 0:
        dica = f"Aviso: Seu saldo de {mes_selecionado} está zerado."
    elif saldo < (current_user.renda_fixa * 0.2):
        dica = "Sobrou um pouco! Considere focar em sua reserva."
    else:
        dica = "Excelente gestão: Aloque ao menos 20% em investimentos."

    return render_template('index.html', 
                           gastos=gastos_do_mes, 
                           resumo=resumo_categorias,
                           renda=current_user.renda_fixa, 
                           total_gasto=total_gasto,
                           saldo=saldo,
                           dica=dica,
                           mes_selecionado=mes_selecionado)

@app.route('/deletar/<int:id_gasto>')
@login_required
def deletar(id_gasto):
    gasto = Gasto.query.get_or_404(id_gasto)

    if gasto.user_id == current_user.id:
        mes_do_gasto = gasto.mes
        db.session.delete(gasto)
        db.session.commit()
        return redirect(url_for('index', mes=mes_do_gasto))
        
    return redirect(url_for('index'))

with app.app_context():
    db.create_all()

if __name__ == '__main__':
    app.run(debug=True)






