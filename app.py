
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
# BUSCAR CLIENTE PELO NOME
# ==============================================================================

def buscar_cliente_por_nome(nome):
    return execute_query(
        """
        SELECT id_usuario, nome
        FROM usuarios
        WHERE LOWER(TRIM(nome)) = LOWER(TRIM(%s))
        """,
        (nome,)
    )


# ==============================================================================
# PÁGINAS PRINCIPAIS
# ==============================================================================


@app.route("/")
@login_obrigatorio
def index():

    total_usuarios = execute_one(
        "SELECT COUNT(*) AS total FROM usuarios"
    )["total"]

    total_sugestoes = execute_one(
        "SELECT COUNT(*) AS total FROM sugestoes"
    )["total"]

    total_encomendas = execute_one(
        "SELECT COUNT(*) AS total FROM encomendas"
    )["total"]

    return render_template(
        "index.html",
        total_usuarios=total_usuarios,
        total_sugestoes=total_sugestoes,
        total_encomendas=total_encomendas
    )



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


# EDITAR CLIENTE

@app.route("/editar_usuario/<int:id>", methods=["GET", "POST"])
@login_obrigatorio
def editar_usuario(id):
    usuario = execute_one(
        """
        SELECT id_usuario AS id, nome, email
        FROM usuarios
        WHERE id_usuario = %s
        """,
        (id,)
    )

    if not usuario:
        flash("Cliente não encontrado.", "danger")
        return redirect(url_for("listagem"))

    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        email = request.form.get("email", "").strip().lower()

        if not nome or not email:
            flash("Preencha todos os campos.", "danger")
            return render_template("editar_usuario.html", usuario=usuario)

        existente = execute_one(
            """
            SELECT id_usuario
            FROM usuarios
            WHERE email = %s AND id_usuario != %s
            """,
            (email, id)
        )

        if existente:
            flash("Este e-mail já está sendo utilizado.", "danger")
            return render_template("editar_usuario.html", usuario=usuario)

        execute_query(
            """
            UPDATE usuarios
            SET nome = %s, email = %s
            WHERE id_usuario = %s
            """,
            (nome, email, id)
        )

        flash("Cliente atualizado com sucesso!", "success")
        return redirect(url_for("listagem"))

    return render_template("editar_usuario.html", usuario=usuario)


# REMOVER CLIENTE

@app.route("/remover_usuario/<int:id>", methods=["POST"])
@login_obrigatorio
def remover_usuario(id):
    usuario = execute_one(
        "SELECT id_usuario FROM usuarios WHERE id_usuario = %s",
        (id,)
    )

    if not usuario:
        flash("Cliente não encontrado.", "danger")
        return redirect(url_for("listagem"))

    sugestoes = execute_one(
        "SELECT id_sugestao FROM sugestoes WHERE usuario_id = %s LIMIT 1",
        (id,)
    )

    encomendas = execute_one(
        "SELECT id_encomenda FROM encomendas WHERE usuario_id = %s LIMIT 1",
        (id,)
    )

    if sugestoes or encomendas:
        flash(
            "Não é possível remover este cliente, pois ele possui sugestões ou encomendas cadastradas.",
            "warning"
        )
        return redirect(url_for("listagem"))

    execute_query(
        "DELETE FROM usuarios WHERE id_usuario = %s",
        (id,)
    )

    flash("Cliente removido com sucesso!", "success")
    return redirect(url_for("listagem"))


# ==============================================================================
# SUGESTÕES
# ==============================================================================

@app.route("/cadastrar_sugestao", methods=["GET", "POST"])
@login_obrigatorio
def cadastrar_sugestao():
    if request.method == "POST":
        nome_cliente = request.form.get("nome_cliente", "").strip()
        sugestao = request.form.get("sugestao", "").strip()

        if not nome_cliente or not sugestao:
            flash("Preencha todos os campos.", "danger")
            return render_template("cadastrar_sugestao.html")

        clientes = buscar_cliente_por_nome(nome_cliente)

        if len(clientes) == 0:
            flash("Não existe cliente cadastrado com esse nome.", "danger")
            return render_template("cadastrar_sugestao.html")

        if len(clientes) > 1:
            flash("Existe mais de um cliente com esse nome. Informe um nome que identifique o cliente.", "warning")
            return render_template("cadastrar_sugestao.html")

        usuario_id = clientes[0]["id_usuario"]

        execute_insert(
            """
            INSERT INTO sugestoes (usuario_id, sugestao)
            VALUES (%s, %s)
            """,
            (usuario_id, sugestao)
        )

        flash("Sugestão cadastrada com sucesso!", "success")
        return redirect(url_for("listar_sugestao"))

    return render_template("cadastrar_sugestao.html")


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


# EDITAR SUGESTÃO

@app.route("/editar_sugestao/<int:id>", methods=["GET", "POST"])
@login_obrigatorio
def editar_sugestao(id):
    sugestao = execute_one(
        """
        SELECT
            s.id_sugestao AS id,
            s.usuario_id,
            s.sugestao,
            u.nome
        FROM sugestoes s
        INNER JOIN usuarios u
            ON s.usuario_id = u.id_usuario
        WHERE s.id_sugestao = %s
        """,
        (id,)
    )

    if not sugestao:
        flash("Sugestão não encontrada.", "danger")
        return redirect(url_for("listar_sugestao"))

    if request.method == "POST":
        nome_cliente = request.form.get("nome_cliente", "").strip()
        texto = request.form.get("sugestao", "").strip()

        if not nome_cliente or not texto:
            flash("Preencha todos os campos.", "danger")
            return render_template(
                "editar_sugestao.html",
                sugestao=sugestao
            )

        clientes = buscar_cliente_por_nome(nome_cliente)

        if len(clientes) == 0:
            flash("Não existe cliente cadastrado com esse nome.", "danger")
            return render_template(
                "editar_sugestao.html",
                sugestao=sugestao
            )

        if len(clientes) > 1:
            flash("Existe mais de um cliente com esse nome. Informe um nome que identifique o cliente.", "warning")
            return render_template(
                "editar_sugestao.html",
                sugestao=sugestao
            )

        usuario_id = clientes[0]["id_usuario"]

        execute_query(
            """
            UPDATE sugestoes
            SET usuario_id = %s, sugestao = %s
            WHERE id_sugestao = %s
            """,
            (usuario_id, texto, id)
        )

        flash("Sugestão atualizada com sucesso!", "success")
        return redirect(url_for("listar_sugestao"))

    return render_template(
        "editar_sugestao.html",
        sugestao=sugestao
    )


# REMOVER SUGESTÃO

@app.route("/remover_sugestao/<int:id>", methods=["POST"])
@login_obrigatorio
def remover_sugestao(id):
    sugestao = execute_one(
        "SELECT id_sugestao FROM sugestoes WHERE id_sugestao = %s",
        (id,)
    )

    if not sugestao:
        flash("Sugestão não encontrada.", "danger")
        return redirect(url_for("listar_sugestao"))

    execute_query(
        "DELETE FROM sugestoes WHERE id_sugestao = %s",
        (id,)
    )

    flash("Sugestão removida com sucesso!", "success")
    return redirect(url_for("listar_sugestao"))


# ==============================================================================
# ENCOMENDAS
# ==============================================================================

@app.route("/cadastrar_encomenda", methods=["GET", "POST"])
@login_obrigatorio
def cadastrar_encomenda():
    if request.method == "POST":
        nome_cliente = request.form.get("nome_cliente", "").strip()
        produto = request.form.get("produto", "").strip()
        data_entrega = request.form.get("data_entrega", "").strip()

        if not nome_cliente or not produto or not data_entrega:
            flash("Preencha todos os campos.", "danger")
            return render_template("cadastrar_encomenda.html")

        clientes = buscar_cliente_por_nome(nome_cliente)

        if len(clientes) == 0:
            flash("Não existe cliente cadastrado com esse nome.", "danger")
            return render_template("cadastrar_encomenda.html")

        if len(clientes) > 1:
            flash("Existe mais de um cliente com esse nome. Informe um nome que identifique o cliente.", "warning")
            return render_template("cadastrar_encomenda.html")

        usuario_id = clientes[0]["id_usuario"]

        execute_insert(
            """
            INSERT INTO encomendas (usuario_id, produto, data_entrega)
            VALUES (%s, %s, %s)
            """,
            (usuario_id, produto, data_entrega)
        )

        flash("Encomenda cadastrada com sucesso!", "success")
        return redirect(url_for("listar_encomenda"))

    return render_template("cadastrar_encomenda.html")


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


# EDITAR ENCOMENDA

@app.route("/editar_encomenda/<int:id>", methods=["GET", "POST"])
@login_obrigatorio
def editar_encomenda(id):
    encomenda = execute_one(
        """
        SELECT
            e.id_encomenda AS id,
            e.usuario_id,
            e.produto,
            e.data_entrega,
            u.nome
        FROM encomendas e
        INNER JOIN usuarios u
            ON e.usuario_id = u.id_usuario
        WHERE e.id_encomenda = %s
        """,
        (id,)
    )

    if not encomenda:
        flash("Encomenda não encontrada.", "danger")
        return redirect(url_for("listar_encomenda"))

    if request.method == "POST":
        nome_cliente = request.form.get("nome_cliente", "").strip()
        produto = request.form.get("produto", "").strip()
        data_entrega = request.form.get("data_entrega", "").strip()

        if not nome_cliente or not produto or not data_entrega:
            flash("Preencha todos os campos.", "danger")
            return render_template(
                "editar_encomenda.html",
                encomenda=encomenda
            )

        clientes = buscar_cliente_por_nome(nome_cliente)

        if len(clientes) == 0:
            flash("Não existe cliente cadastrado com esse nome.", "danger")
            return render_template(
                "editar_encomenda.html",
                encomenda=encomenda
            )

        if len(clientes) > 1:
            flash("Existe mais de um cliente com esse nome. Informe um nome que identifique o cliente.", "warning")
            return render_template(
                "editar_encomenda.html",
                encomenda=encomenda
            )

        usuario_id = clientes[0]["id_usuario"]

        execute_query(
            """
            UPDATE encomendas
            SET usuario_id = %s, produto = %s, data_entrega = %s
            WHERE id_encomenda = %s
            """,
            (usuario_id, produto, data_entrega, id)
        )

        flash("Encomenda atualizada com sucesso!", "success")
        return redirect(url_for("listar_encomenda"))

    return render_template(
        "editar_encomenda.html",
        encomenda=encomenda
    )


# REMOVER ENCOMENDA

@app.route("/remover_encomenda/<int:id>", methods=["POST"])
@login_obrigatorio
def remover_encomenda(id):
    encomenda = execute_one(
        "SELECT id_encomenda FROM encomendas WHERE id_encomenda = %s",
        (id,)
    )

    if not encomenda:
        flash("Encomenda não encontrada.", "danger")
        return redirect(url_for("listar_encomenda"))

    execute_query(
        "DELETE FROM encomendas WHERE id_encomenda = %s",
        (id,)
    )

    flash("Encomenda removida com sucesso!", "success")
    return redirect(url_for("listar_encomenda"))


@app.errorhandler(404)
def pagina_nao_encontrada(erro):
    return render_template("404.html"), 404


@app.errorhandler(500)
def erro_interno(erro):
    return render_template("500.html"), 500


# ==============================================================================
# EXECUÇÃO
# ==============================================================================

if __name__ == "__main__":
    app.run(debug=True)
