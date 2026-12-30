import sqlite3
import hashlib
import secrets
from datetime import datetime, timedelta

ARQUIVO_DB = "iamax.db"

def conectar():
    conn = sqlite3.connect(ARQUIVO_DB)
    conn.row_factory = sqlite3.Row
    return conn

def iniciar_banco():
    conn = conectar()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            senha_hash TEXT NOT NULL,
            plano_ativo INTEGER DEFAULT 0,
            plano_ate TEXT,
            criado_em TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS sessoes (
            token TEXT PRIMARY KEY,
            usuario_id INTEGER NOT NULL,
            criado_em TEXT NOT NULL,
            FOREIGN KEY (usuario_id) REFERENCES usuarios (id)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS analises (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario_id INTEGER NOT NULL,
            data TEXT NOT NULL,
            linguagem TEXT NOT NULL,
            trecho TEXT NOT NULL,
            codigo TEXT NOT NULL,
            explicacao TEXT NOT NULL,
            FOREIGN KEY (usuario_id) REFERENCES usuarios (id)
        )
    """)

    conn.commit()
    conn.close()

def gerar_hash(senha):
    return hashlib.sha256(senha.encode("utf-8")).hexdigest()

def cadastrar_usuario(nome, email, senha):
    nome = nome.strip()
    email = email.strip().lower()
    if not nome or not email or len(senha) < 4:
        return False, "Preencha nome, e-mail e uma senha com pelo menos 4 caracteres."

    conn = conectar()
    cur = conn.cursor()
    try:
        cur.execute(
            "INSERT INTO usuarios (nome, email, senha_hash, plano_ativo, criado_em) VALUES (?, ?, ?, 0, ?)",
            (nome, email, gerar_hash(senha), datetime.now().strftime("%d/%m/%Y %H:%M:%S"))
        )
        conn.commit()
        return True, "Conta criada com sucesso! Faça login para escolher seu plano."
    except sqlite3.IntegrityError:
        return False, "Este e-mail já está cadastrado."
    finally:
        conn.close()

def autenticar_usuario(email, senha):
    email = email.strip().lower()
    conn = conectar()
    cur = conn.cursor()
    cur.execute(
        "SELECT id, nome, email, plano_ativo, plano_ate FROM usuarios WHERE email = ? AND senha_hash = ?",
        (email, gerar_hash(senha))
    )
    usuario = cur.fetchone()

    if not usuario:
        conn.close()
        return None, "E-mail ou senha incorretos."

    token = secrets.token_hex(24)
    cur.execute(
        "INSERT INTO sessoes (token, usuario_id, criado_em) VALUES (?, ?, ?)",
        (token, usuario["id"], datetime.now().strftime("%d/%m/%Y %H:%M:%S"))
    )
    conn.commit()
    conn.close()

    return {
        "token": token,
        "id": usuario["id"],
        "nome": usuario["nome"],
        "email": usuario["email"],
        "plano_ativo": verificar_validade_plano(usuario["plano_ativo"], usuario["plano_ate"]),
        "plano_ate": usuario["plano_ate"],
    }, "Login realizado!"

def verificar_validade_plano(plano_ativo, plano_ate):
    if not plano_ativo:
        return False
    if plano_ate:
        try:
            vencimento = datetime.strptime(plano_ate, "%Y-%m-%d %H:%M:%S")
            if datetime.now() > vencimento:
                return False
        except ValueError:
            pass
    return True

def ativar_plano_usuario(usuario_id, dias=30):
    vencimento = (datetime.now() + timedelta(days=dias)).strftime("%Y-%m-%d %H:%M:%S")
    conn = conectar()
    cur = conn.cursor()
    cur.execute(
        "UPDATE usuarios SET plano_ativo = 1, plano_ate = ? WHERE id = ?",
        (vencimento, usuario_id)
    )
    conn.commit()
    conn.close()

def obter_usuario_por_token(token):
    if not token:
        return None
    conn = conectar()
    cur = conn.cursor()
    cur.execute("""
        SELECT u.id, u.nome, u.email, u.plano_ativo, u.plano_ate
        FROM sessoes s
        JOIN usuarios u ON u.id = s.usuario_id
        WHERE s.token = ?
    """, (token,))
    row = cur.fetchone()
    conn.close()
    if not row:
        return None
    dados = dict(row)
    dados["plano_ativo"] = verificar_validade_plano(dados["plano_ativo"], dados["plano_ate"])
    return dados

def encerrar_sessao(token):
    if not token:
        return
    conn = conectar()
    cur = conn.cursor()
    cur.execute("DELETE FROM sessoes WHERE token = ?", (token,))
    conn.commit()
    conn.close()

def salvar_analise_usuario(usuario_id, linguagem, codigo, explicacao):
    primeira_linha = codigo.strip().splitlines().pop(0)[:55] if codigo.strip() else "(vazio)"
    conn = conectar()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO analises (usuario_id, data, linguagem, trecho, codigo, explicacao) VALUES (?, ?, ?, ?, ?, ?)",
        (
            usuario_id,
            datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
            linguagem.upper(),
            primeira_linha,
            codigo,
            explicacao,
        )
    )
    conn.commit()
    conn.close()

def listar_analises_usuario(usuario_id):
    conn = conectar()
    cur = conn.cursor()
    cur.execute(
        "SELECT data, linguagem, trecho, codigo, explicacao FROM analises WHERE usuario_id = ? ORDER BY id DESC LIMIT 30",
        (usuario_id,)
    )
    linhas = [dict(r) for r in cur.fetchall()]
    conn.close()
    return linhas

def limpar_analises_usuario(usuario_id):
    conn = conectar()
    cur = conn.cursor()
    cur.execute("DELETE FROM analises WHERE usuario_id = ?", (usuario_id,))
    conn.commit()
    conn.close()
