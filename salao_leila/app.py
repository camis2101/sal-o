from flask import Flask, render_template, request, jsonify, redirect, url_for, session
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
from datetime import datetime, timedelta, date
import functools
import os

app = Flask(__name__)
app.secret_key = 'salao_leila_secret_2024_xK9#mP'
DB_PATH = 'salao_leila.db'

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.executescript('''
        CREATE TABLE IF NOT EXISTS admin (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario TEXT NOT NULL UNIQUE,
            senha_hash TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS clientes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            telefone TEXT NOT NULL UNIQUE,
            email TEXT,
            senha_hash TEXT,
            criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS servicos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            duracao_min INTEGER NOT NULL,
            preco REAL NOT NULL,
            ativo INTEGER DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS agendamentos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cliente_id INTEGER NOT NULL,
            data DATE NOT NULL,
            hora TIME NOT NULL,
            status TEXT DEFAULT 'pendente',
            observacoes TEXT,
            criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (cliente_id) REFERENCES clientes(id)
        );
        CREATE TABLE IF NOT EXISTS agendamento_servicos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            agendamento_id INTEGER NOT NULL,
            servico_id INTEGER NOT NULL,
            status_servico TEXT DEFAULT 'pendente',
            FOREIGN KEY (agendamento_id) REFERENCES agendamentos(id),
            FOREIGN KEY (servico_id) REFERENCES servicos(id)
        );
    ''')
    cur.execute("SELECT COUNT(*) FROM admin")
    if cur.fetchone()[0] == 0:
        cur.execute("INSERT INTO admin (usuario, senha_hash) VALUES (?,?)",
                    ('leila@salao.com', generate_password_hash('leila123')))
    cur.execute("SELECT COUNT(*) FROM servicos")
    if cur.fetchone()[0] == 0:
        servicos = [
            ('Corte Feminino',60,80.0),('Corte Masculino',30,45.0),
            ('Coloracao',120,180.0),('Mechas / Luzes',150,220.0),
            ('Escova Progressiva',180,280.0),('Hidratacao',60,90.0),
            ('Manicure',45,40.0),('Pedicure',60,50.0),
            ('Sobrancelha',20,25.0),('Escova Modeladora',60,70.0),
        ]
        cur.executemany("INSERT INTO servicos (nome, duracao_min, preco) VALUES (?,?,?)", servicos)
    cur.execute("SELECT COUNT(*) FROM clientes")
    if cur.fetchone()[0] == 0:
        senha = generate_password_hash('123456')
        clientes = [
            ('Ana Paula Silva','(11) 98765-4321','ana@email.com',senha),
            ('Maria Souza','(11) 91234-5678','maria@email.com',senha),
            ('Carla Mendes','(11) 99876-5432','carla@email.com',senha),
        ]
        cur.executemany("INSERT INTO clientes (nome, telefone, email, senha_hash) VALUES (?,?,?,?)", clientes)
        today = date.today()
        demos = [
            (1,str(today+timedelta(days=2)),'09:00','confirmado'),
            (2,str(today+timedelta(days=3)),'14:00','pendente'),
            (1,str(today+timedelta(days=7)),'10:00','pendente'),
            (3,str(today-timedelta(days=5)),'11:00','concluido'),
            (2,str(today-timedelta(days=10)),'15:00','concluido'),
        ]
        for d in demos:
            cur.execute("INSERT INTO agendamentos (cliente_id, data, hora, status) VALUES (?,?,?,?)", d)
            ag_id = cur.lastrowid
            cur.execute("INSERT INTO agendamento_servicos (agendamento_id, servico_id, status_servico) VALUES (?,?,?)",(ag_id,1,d[3]))
            if ag_id%2==0:
                cur.execute("INSERT INTO agendamento_servicos (agendamento_id, servico_id, status_servico) VALUES (?,?,?)",(ag_id,6,d[3]))
    conn.commit()
    conn.close()

def login_cliente_required(f):
    @functools.wraps(f)
    def decorated(*args,**kwargs):
        if not session.get('cliente_id'): return redirect(url_for('login'))
        return f(*args,**kwargs)
    return decorated

def login_admin_required(f):
    @functools.wraps(f)
    def decorated(*args,**kwargs):
        if not session.get('admin'): return redirect(url_for('login'))
        return f(*args,**kwargs)
    return decorated

def api_cliente_required(f):
    @functools.wraps(f)
    def decorated(*args,**kwargs):
        if not session.get('cliente_id'):
            return jsonify({'erro':'Nao autorizado','redirect':'/login'}),401
        return f(*args,**kwargs)
    return decorated

def api_admin_required(f):
    @functools.wraps(f)
    def decorated(*args,**kwargs):
        if not session.get('admin'):
            return jsonify({'erro':'Nao autorizado','redirect':'/login'}),401
        return f(*args,**kwargs)
    return decorated

@app.route('/')
def index():
    if session.get('admin'): return redirect(url_for('proprietaria'))
    if session.get('cliente_id'): return redirect(url_for('cliente'))
    return redirect(url_for('login'))

@app.route('/login')
def login():
    if session.get('admin'): return redirect(url_for('proprietaria'))
    if session.get('cliente_id'): return redirect(url_for('cliente'))
    return render_template('login.html')

@app.route('/api/auth/login-cliente', methods=['POST'])
def api_login_cliente():
    data = request.json
    conn = get_db()
    c = conn.execute("SELECT * FROM clientes WHERE telefone=?", (data.get('telefone','').strip(),)).fetchone()
    conn.close()
    if not c: return jsonify({'success':False,'erro':'Telefone nao cadastrado.'})
    if not c['senha_hash'] or not check_password_hash(c['senha_hash'], data.get('senha','')):
        return jsonify({'success':False,'erro':'Senha incorreta.'})
    session.clear()
    session['cliente_id']=c['id']; session['cliente_nome']=c['nome']; session['cliente_telefone']=c['telefone']
    return jsonify({'success':True,'redirect':'/area-cliente'})

@app.route('/api/auth/login-admin', methods=['POST'])
def api_login_admin():
    data = request.json
    conn = get_db()
    a = conn.execute("SELECT * FROM admin WHERE usuario=?", (data.get('usuario','').strip(),)).fetchone()
    conn.close()
    if not a or not check_password_hash(a['senha_hash'], data.get('senha','')):
        return jsonify({'success':False,'erro':'Usuario ou senha incorretos.'})
    session.clear()
    session['admin']=True; session['admin_usuario']=a['usuario']
    return jsonify({'success':True,'redirect':'/gestao'})

@app.route('/api/auth/cadastro-cliente', methods=['POST'])
def api_cadastro_cliente():
    data = request.json
    nome=data.get('nome','').strip(); telefone=data.get('telefone','').strip()
    email=data.get('email','').strip(); senha=data.get('senha',''); confirmar=data.get('confirmar','')
    if not nome or not telefone or not senha:
        return jsonify({'success':False,'erro':'Preencha todos os campos obrigatorios.'})
    if senha!=confirmar: return jsonify({'success':False,'erro':'As senhas nao coincidem.'})
    if len(senha)<6: return jsonify({'success':False,'erro':'Senha deve ter no minimo 6 caracteres.'})
    conn = get_db()
    try:
        cur=conn.cursor()
        cur.execute("INSERT INTO clientes (nome, telefone, email, senha_hash) VALUES (?,?,?,?)",
                    (nome,telefone,email,generate_password_hash(senha)))
        conn.commit(); cid=cur.lastrowid; conn.close()
        session.clear(); session['cliente_id']=cid; session['cliente_nome']=nome; session['cliente_telefone']=telefone
        return jsonify({'success':True,'redirect':'/area-cliente'})
    except sqlite3.IntegrityError:
        conn.close(); return jsonify({'success':False,'erro':'Este telefone ja esta cadastrado.'})

@app.route('/api/auth/logout')
def logout():
    session.clear(); return redirect(url_for('login'))

@app.route('/api/auth/sessao')
def sessao():
    if session.get('admin'): return jsonify({'tipo':'admin','usuario':session.get('admin_usuario')})
    if session.get('cliente_id'): return jsonify({'tipo':'cliente','id':session['cliente_id'],'nome':session['cliente_nome'],'telefone':session['cliente_telefone']})
    return jsonify({'tipo':None})

@app.route('/area-cliente')
@login_cliente_required
def cliente():
    return render_template('cliente.html', cliente_nome=session['cliente_nome'], cliente_telefone=session['cliente_telefone'])

@app.route('/gestao')
@login_admin_required
def proprietaria():
    return render_template('proprietaria.html', admin_usuario=session['admin_usuario'])

@app.route('/api/servicos')
def api_servicos():
    conn=get_db()
    s=conn.execute("SELECT * FROM servicos WHERE ativo=1 ORDER BY nome").fetchall()
    conn.close(); return jsonify([dict(x) for x in s])

@app.route('/api/clientes', methods=['GET'])
@api_admin_required
def api_clientes():
    conn=get_db()
    c=conn.execute("SELECT id,nome,telefone,email,criado_em FROM clientes ORDER BY nome").fetchall()
    conn.close(); return jsonify([dict(x) for x in c])

@app.route('/api/agendamentos', methods=['POST'])
@api_cliente_required
def api_criar_agendamento():
    data=request.json; cliente_id=session['cliente_id']
    data_ag=data['data']; hora_ag=data['hora']; servicos_ids=data['servicos']; obs=data.get('observacoes','')
    conn=get_db(); cur=conn.cursor()
    sem_ini=datetime.strptime(data_ag,'%Y-%m-%d').date(); sem_ini-=timedelta(days=sem_ini.weekday())
    outros=conn.execute(
        "SELECT a.id,a.data,a.hora FROM agendamentos a WHERE a.cliente_id=? AND a.data BETWEEN ? AND ? AND a.status NOT IN ('cancelado','concluido')",
        (cliente_id,str(sem_ini),str(sem_ini+timedelta(days=6)))
    ).fetchall()
    sugestao=None
    if outros: sugestao={'tem_outros':True,'agendamentos':[{'data':r['data'],'hora':r['hora']} for r in outros]}
    cur.execute("INSERT INTO agendamentos (cliente_id, data, hora, status, observacoes) VALUES (?,?,?,?,?)",(cliente_id,data_ag,hora_ag,'pendente',obs))
    ag_id=cur.lastrowid
    for sid in servicos_ids: cur.execute("INSERT INTO agendamento_servicos (agendamento_id, servico_id) VALUES (?,?)",(ag_id,sid))
    conn.commit(); conn.close()
    return jsonify({'success':True,'agendamento_id':ag_id,'sugestao':sugestao})

@app.route('/api/agendamentos/meus')
@api_cliente_required
def api_meus_agendamentos():
    cid=session['cliente_id']
    ini=request.args.get('data_ini','2000-01-01'); fim=request.args.get('data_fim','2099-12-31')
    conn=get_db()
    ags=conn.execute(
        """SELECT a.id,a.data,a.hora,a.status,a.observacoes,
                  GROUP_CONCAT(s.nome,' | ') as servicos_nomes, SUM(s.preco) as total
           FROM agendamentos a JOIN agendamento_servicos ags ON ags.agendamento_id=a.id
           JOIN servicos s ON s.id=ags.servico_id
           WHERE a.cliente_id=? AND a.data BETWEEN ? AND ?
           GROUP BY a.id ORDER BY a.data DESC,a.hora DESC""",
        (cid,ini,fim)
    ).fetchall(); conn.close(); return jsonify([dict(a) for a in ags])

@app.route('/api/agendamentos/todos')
@api_admin_required
def api_todos_agendamentos():
    ini=request.args.get('data_ini',str(date.today()))
    fim=request.args.get('data_fim',str(date.today()+timedelta(days=30)))
    conn=get_db()
    ags=conn.execute(
        """SELECT a.id,a.data,a.hora,a.status,a.observacoes,
                  c.nome as cliente_nome,c.telefone,
                  GROUP_CONCAT(s.nome,' | ') as servicos_nomes, SUM(s.preco) as total
           FROM agendamentos a JOIN clientes c ON c.id=a.cliente_id
           JOIN agendamento_servicos ags ON ags.agendamento_id=a.id
           JOIN servicos s ON s.id=ags.servico_id
           WHERE a.data BETWEEN ? AND ?
           GROUP BY a.id ORDER BY a.data ASC,a.hora ASC""",
        (ini,fim)
    ).fetchall(); conn.close(); return jsonify([dict(a) for a in ags])

@app.route('/api/agendamentos/<int:ag_id>/status', methods=['PUT'])
@api_admin_required
def api_status_agendamento(ag_id):
    data=request.json; s=data['status']; conn=get_db()
    conn.execute("UPDATE agendamentos SET status=? WHERE id=?",(s,ag_id))
    if s in ('concluido','cancelado'):
        conn.execute("UPDATE agendamento_servicos SET status_servico=? WHERE agendamento_id=?",(s,ag_id))
    conn.commit(); conn.close(); return jsonify({'success':True})

@app.route('/api/agendamentos/<int:ag_id>', methods=['PUT'])
def api_editar_agendamento(ag_id):
    data=request.json; conn=get_db()
    ag=conn.execute("SELECT * FROM agendamentos WHERE id=?",(ag_id,)).fetchone()
    if not ag: conn.close(); return jsonify({'success':False,'erro':'Nao encontrado'})
    if not session.get('admin'):
        if not session.get('cliente_id') or ag['cliente_id']!=session['cliente_id']:
            conn.close(); return jsonify({'success':False,'erro':'Sem permissao'}),403
        if datetime.strptime(ag['data'],'%Y-%m-%d').date()<=date.today()+timedelta(days=2):
            conn.close(); return jsonify({'success':False,'erro':'Alteracao permitida somente ate 2 dias antes. Ligue para o salao.'})
    conn.execute("UPDATE agendamentos SET data=?,hora=?,observacoes=? WHERE id=?",
                 (data['data'],data['hora'],data.get('observacoes',ag['observacoes']),ag_id))
    conn.commit(); conn.close(); return jsonify({'success':True})

@app.route('/api/agendamentos/<int:ag_id>', methods=['DELETE'])
def api_cancelar_agendamento(ag_id):
    conn=get_db()
    ag=conn.execute("SELECT * FROM agendamentos WHERE id=?",(ag_id,)).fetchone()
    if not ag: conn.close(); return jsonify({'success':False,'erro':'Nao encontrado'})
    if not session.get('admin'):
        if not session.get('cliente_id') or ag['cliente_id']!=session['cliente_id']:
            conn.close(); return jsonify({'success':False,'erro':'Sem permissao'}),403
        if datetime.strptime(ag['data'],'%Y-%m-%d').date()<=date.today()+timedelta(days=2):
            conn.close(); return jsonify({'success':False,'erro':'Cancelamento so por telefone com menos de 2 dias.'})
    conn.execute("UPDATE agendamentos SET status='cancelado' WHERE id=?",(ag_id,))
    conn.execute("UPDATE agendamento_servicos SET status_servico='cancelado' WHERE agendamento_id=?",(ag_id,))
    conn.commit(); conn.close(); return jsonify({'success':True})

@app.route('/api/relatorios/semanal')
@api_admin_required
def api_relatorio_semanal():
    semana=int(request.args.get('semanas_atras',0)); hoje=date.today()
    ini=hoje-timedelta(days=hoje.weekday())-timedelta(weeks=semana); fim=ini+timedelta(days=6)
    conn=get_db()
    resumo=conn.execute(
        """SELECT COUNT(DISTINCT a.id) as total_ag, SUM(s.preco) as receita_total,
                  COUNT(CASE WHEN a.status='concluido' THEN 1 END) as concluidos,
                  COUNT(CASE WHEN a.status='cancelado' THEN 1 END) as cancelados,
                  COUNT(CASE WHEN a.status='pendente' THEN 1 END) as pendentes
           FROM agendamentos a JOIN agendamento_servicos ags ON ags.agendamento_id=a.id
           JOIN servicos s ON s.id=ags.servico_id WHERE a.data BETWEEN ? AND ?""",
        (str(ini),str(fim))
    ).fetchone()
    top=conn.execute(
        """SELECT s.nome, COUNT(*) as qtd, SUM(s.preco) as receita
           FROM agendamento_servicos ags JOIN agendamentos a ON a.id=ags.agendamento_id
           JOIN servicos s ON s.id=ags.servico_id WHERE a.data BETWEEN ? AND ?
           GROUP BY s.id ORDER BY qtd DESC LIMIT 5""",
        (str(ini),str(fim))
    ).fetchall()
    por_dia=conn.execute(
        """SELECT a.data, COUNT(DISTINCT a.id) as agendamentos, SUM(s.preco) as receita
           FROM agendamentos a JOIN agendamento_servicos ags ON ags.agendamento_id=a.id
           JOIN servicos s ON s.id=ags.servico_id WHERE a.data BETWEEN ? AND ?
           GROUP BY a.data ORDER BY a.data""",
        (str(ini),str(fim))
    ).fetchall()
    historico=[]
    for i in range(7,-1,-1):
        si=hoje-timedelta(days=hoje.weekday())-timedelta(weeks=i); sf=si+timedelta(days=6)
        r=conn.execute(
            """SELECT SUM(s.preco) as receita, COUNT(DISTINCT a.id) as ags
               FROM agendamentos a JOIN agendamento_servicos ags ON ags.agendamento_id=a.id
               JOIN servicos s ON s.id=ags.servico_id WHERE a.data BETWEEN ? AND ? AND a.status!='cancelado'""",
            (str(si),str(sf))
        ).fetchone()
        historico.append({'semana':si.strftime('%d/%m'),'receita':r['receita'] or 0,'agendamentos':r['ags'] or 0})
    conn.close()
    return jsonify({'periodo':{'inicio':str(ini),'fim':str(fim)},'resumo':dict(resumo),
                    'top_servicos':[dict(s) for s in top],'por_dia':[dict(d) for d in por_dia],'historico_semanas':historico})

@app.route('/api/horarios-disponiveis')
def api_horarios_disponiveis():
    data_str=request.args.get('data')
    if not data_str: return jsonify([])
    ocupados=get_db().execute("SELECT hora FROM agendamentos WHERE data=? AND status NOT IN ('cancelado')",(data_str,)).fetchall()
    ocupados_set={r['hora'] for r in ocupados}; horarios=[]; hora=8*60
    while hora<19*60:
        h=f"{hora//60:02d}:{hora%60:02d}"
        if h not in ocupados_set: horarios.append(h)
        hora+=30
    return jsonify(horarios)

if __name__=='__main__':
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    init_db()
    print("Salao da Leila rodando em http://localhost:5000")
    print("Admin: leila@salao.com / leila123")
    print("Clientes demo: (11) 98765-4321 / 123456")
    app.run(debug=True, port=5000)
