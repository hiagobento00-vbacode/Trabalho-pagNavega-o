
import os
from functools import wraps

from dotenv import load_dotenv
from flask import Flask, flash, redirect, render_template, request, session, url_for
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import check_password_hash, generate_password_hash

from db import execute_insert, execute_one, execute_query


# ==============================================================================
# CONFIGURAÇÃO
# ==============================================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "chave_temporaria_brownie_mania")

CSRFProtect(app)


# ==============================================================================
# AUTENTICAÇÃO
# ==============================================================================

def login_obrigatorio(funcao):
    @wraps(funcao)
    def verificar_login(*args, **kwargs):
        if "usuario_id" not in session:
            flash("Faça login para acessar esta página.", "warning")
            return redirect(url_for("login"))

        return funcao(*args, **kwargs)

    return verificar_login


# ==============================================================================
# PÁGINAS PRINCIPAIS
# ==============================================================================

@app.route("/")
@login_obrigatorio
def index():
    return render_template("index.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if "usuario_id" in session:
        return redirect(url_for("index"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        senha = request.form.get("senha", "")

        if not email or not senha:
            flash("Preencha o e-mail e a senha.", "danger")
            return render_template("login.html")

        usuario = execute_one(
            """
            SELECT id_usuario AS id, nome, email, senha
            FROM usuarios
            WHERE email = %s
            """,
            (email,)
        )

        if usuario and check_password_hash(usuario["senha"], senha):
            session.clear()
            session["usuario_id"] = usuario["id"]
            session["usuario_nome"] = usuario["nome"]

            return redirect(url_for("index"))

        flash("E-mail ou senha inválidos.", "danger")

    return render_template("login.html")


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("Você saiu do sistema.", "success")

    return redirect(url_for("login"))


# ==============================================================================
# CLIENTES
# ==============================================================================

@app.route("/cadastrar", methods=["GET", "POST"])
def cadastrar():
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        telefone = request.form.get("telefone", "").strip()
        data_nascimento = request.form.get("data_nascimento") or None
        logradouro = request.form.get("logradouro", "").strip()
        bairro = request.form.get("bairro", "").strip()
        complemento = request.form.get("complemento", "").strip() or None
        numero = request.form.get("numero", "").strip()
        cep = request.form.get("cep", "").strip()
        cidade = request.form.get("cidade", "").strip()
        estado = request.form.get("estado", "").strip()
        email = request.form.get("email", "").strip().lower()
        senha = request.form.get("senha", "")
        confirmar_senha = request.form.get("confirmar_senha", "")

        if senha != confirmar_senha:
            flash("As senhas não coincidem.", "danger")
            return redirect(url_for("cadastrar"))

        existente = execute_one(
            "SELECT id_usuario FROM usuarios WHERE email = %s",
            (email,)
        )

        if existente:
            flash("Este e-mail já está cadastrado.", "danger")
            return redirect(url_for("cadastrar"))

        senha_hash = generate_password_hash(senha)

        execute_insert(
            """
            INSERT INTO usuarios (
                nome, telefone, data_nascimento, logradouro,
                bairro, complemento, numero, cep, cidade,
                estado, email, senha
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                nome, telefone, data_nascimento, logradouro,
                bairro, complemento, numero, cep, cidade,
                estado, email, senha_hash
            )
        )

        flash("Cliente cadastrado com sucesso!", "success")
        return redirect(url_for("login"))

    return render_template("cadastrar.html")


@app.route("/listagem")
@login_obrigatorio
def listagem():
    usuarios = execute_query(
        """
        SELECT
            id_usuario AS id,
            nome,
            email
        FROM usuarios
        ORDER BY nome
        """
    )

    return render_template("listagem.html", usuarios=usuarios)


# ==============================================================================
# SUGESTÕES
# ==============================================================================

@app.route("/cadastrar_sugestao", methods=["GET", "POST"])
@login_obrigatorio
def cadastrar_sugestao():
    usuarios = execute_query(
        "SELECT id_usuario AS id, nome FROM usuarios ORDER BY nome"
    )

    if request.method == "POST":
        usuario_id = request.form.get("usuario_id", type=int)
        sugestao = request.form.get("sugestao", "").strip()

        if not usuario_id or not sugestao:
            flash("Preencha todos os campos.", "danger")
            return render_template(
                "cadastrar_sugestao.html",
                usuarios=usuarios
            )

        cliente = execute_one(
            "SELECT id_usuario FROM usuarios WHERE id_usuario = %s",
            (usuario_id,)
        )

        if not cliente:
            flash("O cliente informado não possui cadastro.", "danger")
            return render_template(
                "cadastrar_sugestao.html",
                usuarios=usuarios
            )

        execute_insert(
            """
            INSERT INTO sugestoes (usuario_id, sugestao)
            VALUES (%s, %s)
            """,
            (usuario_id, sugestao)
        )

        flash("Sugestão cadastrada com sucesso!", "success")
        return redirect(url_for("listar_sugestao"))

    return render_template(
        "cadastrar_sugestao.html",
        usuarios=usuarios
    )


@app.route("/listar_sugestao")
@login_obrigatorio
def listar_sugestao():
    sugestoes = execute_query(
        """
        SELECT
            s.id_sugestao AS id,
            u.nome,
            s.sugestao
        FROM sugestoes s
        INNER JOIN usuarios u
            ON s.usuario_id = u.id_usuario
        ORDER BY s.id_sugestao DESC
        """
    )

    return render_template(
        "listar_sugestao.html",
        sugestoes=sugestoes
    )


# ==============================================================================
# ENCOMENDAS
# ==============================================================================

@app.route("/cadastrar_encomenda", methods=["GET", "POST"])
@login_obrigatorio
def cadastrar_encomenda():
    usuarios = execute_query(
        "SELECT id_usuario AS id, nome FROM usuarios ORDER BY nome"
    )

    if request.method == "POST":
        usuario_id = request.form.get("usuario_id", type=int)
        produto = request.form.get("produto", "").strip()
        data_entrega = request.form.get("data_entrega", "").strip()

        if not usuario_id or not produto or not data_entrega:
            flash("Preencha todos os campos.", "danger")
            return render_template(
                "cadastrar_encomenda.html",
                usuarios=usuarios
            )

        cliente = execute_one(
            "SELECT id_usuario FROM usuarios WHERE id_usuario = %s",
            (usuario_id,)
        )

        if not cliente:
            flash("O cliente informado não possui cadastro.", "danger")
            return render_template(
                "cadastrar_encomenda.html",
                usuarios=usuarios
            )

        execute_insert(
            """
            INSERT INTO encomendas (usuario_id, produto, data_entrega)
            VALUES (%s, %s, %s)
            """,
            (usuario_id, produto, data_entrega)
        )

        flash("Encomenda cadastrada com sucesso!", "success")
        return redirect(url_for("listar_encomenda"))

    return render_template(
        "cadastrar_encomenda.html",
        usuarios=usuarios
    )


@app.route("/listar_encomenda")
@login_obrigatorio
def listar_encomenda():
    encomendas = execute_query(
        """
        SELECT
            e.id_encomenda AS id,
            u.nome,
            e.produto,
            e.data_entrega
        FROM encomendas e
        INNER JOIN usuarios u
            ON e.usuario_id = u.id_usuario
        ORDER BY e.id_encomenda DESC
        """
    )

    return render_template(
        "listar_encomenda.html",
        encomendas=encomendas
    )


# ==============================================================================
# EXECUÇÃO
# ==============================================================================

if __name__ == "__main__":
    app.run(debug=True)
