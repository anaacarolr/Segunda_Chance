from fileinput import filename

import requests
from flask import Flask, request, render_template, flash, redirect, url_for, session, g
import jwt
from dotenv import load_dotenv
import os
from functools import wraps
import cloudinary
import cloudinary.uploader

from routes.routes import (post_login_usuario, post_usuario, post_ong, post_animal, post_denuncia, get_denuncia,
                           get_animais, post_verificar_email, get_cnpj, post_verificar_cnpj, post_login_ong, get_animal,
                           get_animais_adotados, get_animais_disponiveis, get_animais_ong, api_post, api_get, get_ong,
                           put_animal, post_excluir_animal)
load_dotenv()

API_BASE_URL = os.getenv("API_BASE_URL")

app = Flask(__name__)

# Definir a SENHA, em produção colocar em lugar SEGURO
app.config['SECRET_KEY'] = os.getenv("FLASK_SECRET_KEY")

# configurar Cloudnary
cloudinary.config(
    cloud_name=os.getenv("CLOUDINARY_CLOUD_NAME"),
    api_key=os.getenv("CLOUDINARY_API_KEY"),
    api_secret=os.getenv("CLOUDNARY_API_SECRET"),
    secure=True
)

EXTENSOES_PERMITIDAS = {"png", "jpg", "jpeg", "webp"}

def extensao_permitida(nome_arquivo):
    return (
        "." in nome_arquivo
        and nome_arquivo.split(".", 1)[1].lower()
        in EXTENSOES_PERMITIDAS
    )


@app.before_request
def carregar_usuario_logado():
    """
        Executa antes de cada requisição.
        Pega o token da sessão, decodifica a payload e salva no objeto 'g' do Flask.
        """
    token = session.get('access_token')
    print("ewr",token)
    if token:
        try:
            # Decodifica as Claims do token sem precisar da chave secreta
            # (pois o token já foi validado pela API, aqui queremos só ler o payload)
            payload = jwt.decode(token, options={"verify_signature": False})
            g.current_user= {
                "papel": payload.get("papel"),
                "nome": payload.get("nome"),
                "nome_fantasia": payload.get("nome_fantasia", ""),
                "id": payload.get("sub")
            }
        except Exception as e:
            print(f"Erro ao decodificar token: {e}")
            g.current_user = None
    else:
        g.current_user = None

@app.context_processor
def injetar_current_user():
    print("log: injetar_current_user:", g.current_user)
    return dict(current_user=g.current_user)


def login_required(f):
    """
       Decorador para proteger rotas da Aplicação Web.
       Verifica se o token JWT existe na sessão.
       """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('access_token'):
            flash("Você precisa estar logado para acessar!", "danger")
            return redirect(url_for('login_ong'))
        return f(*args, **kwargs)
    return decorated_function

def role_required(papel_exigido):
    """
       Fábrica de decoradores para RBAC (Controle de Acesso).
       Verifica se o usuário está logado e se possui o papel exato exigido.

       Args:
           papel_exigido (str): O papel necessário para acessar a rota (ex: 'admin').
    """

    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # 1. Verifica se está logado (Temos o Token?)
            token = session.get('access_token')
            if not token:
                flash(' Você precisa estar logado para acessar!', 'danger')
                return redirect(url_for('login'))
            try:
                # 2. Decodifica o Crachá (Lemos a Claim sem precisar da chave secreta)
                # verify_signature=False porque a validação real de segurança
                # acontece lá na API quando formos salvar/buscar dados.
                payload = jwt.decode(token, options={"verify_signature": False})

                # 3. Verifica a Permissão (Ele é quem diz ser?)
                if payload.get("papel") != papel_exigido:
                    flash(f'Acesso negado: Requer privilégios de {papel_exigido}!', 'danger',)
                    # Redireciona para uma rota segura (ex: dashboard ou home)
                    return redirect(url_for('login_usuarios'))
            except Exception as e:
            # Se o token for inválido, quebrado ou corrompido
                session.clear()
                print(f'Erro ao decodificar token: {e}')
                flash('Sessão inválida. Por favor, faça login novamente.', 'danger')
                return redirect(url_for('login'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

@app.route('/')
def index():

    if g.current_user:
        print(g.current_user["papel"])
        if g.current_user["papel"] == "ong":
            return redirect(url_for("dashboard_ong"))
        else:
            return redirect(url_for("listar_animais"))
    else:
        return render_template("home.html")


@app.route('/dashboard')
@login_required
def dashboard_ong():
    print("entrou dash ong")
    adotados = get_animais_adotados(g.current_user['id'])
    disponiveis = get_animais_disponiveis(g.current_user['id'])
    return render_template("dashboard_ong.html",  adotados=len(adotados), disponiveis=len(disponiveis))


@app.route("/post_usuario", methods=["GET", "POST"])
def cadastrar_usuario():
    if request.method == 'POST':
        nome = request.form.get("form-nome")
        email = request.form.get("form-email")
        senha = request.form.get("form-senha")
        if not nome:
            flash("Nome obrigatório", 'error')
            return redirect(url_for("cadastrar_usuario"))
        if not email:
            flash("Email obrigatório", 'error')
            return redirect(url_for("cadastrar_usuario"))
        if not senha:
            flash("Senha obrigatório", 'error')
            return redirect(url_for("cadastrar_usuario"))

        # verificar se ja existe usuario com o mesmo email
        email_existe = post_verificar_email(email=email)
        print(email_existe)
        if email_existe["email_existente"]:
            flash("Email existente", 'error')
            return redirect(url_for("cadastrar_usuario"))
        else:
            flash("Cadstrado com sucesso", 'success')

        try:
            new_user = post_usuario(nome=nome, email=email, senha=senha)

            if new_user.status_code == 201:
                flash("Usuário cadastrado com sucesso", "success")
                return redirect(url_for("login_usuarios"))
            else:
                flash("Tente Novamente", 'error')
                return redirect(url_for("cadastrar_usuario"))
        except Exception as e:
            print(e)
            return redirect(url_for("login_usuarios"))
    return render_template("cadastro.html")


@app.route("/login", methods=["GET", "POST"])
def login_usuarios():
    if request.method == 'POST':
        email = request.form.get('form_email')
        senha = request.form.get('form_senha')
        if not email:
            flash("Email obrigatório", 'error')
            return redirect(url_for("login_usuarios"))
        if not senha:
            flash("Senha obrigatório", 'error')
            return redirect(url_for("login_usuarios"))

        rota = "/login_usuario"
        payload = {"email": email, "senha": senha}

        try:
            response = api_post(rota, payload)
            print(response)
            if response is None:
                flash("O servidor está demorando para responder. Tente novamente mais tarde.", "danger")
                return render_template('login.html')
            data = response.json()
            if response.status_code == 200:
                # 2. SEGURANÇA EXTREMA: Guarda o token na sessão criptografada do Flask Web
                # A sessão do Flask gera um cookie HttpOnly automaticamente no navegador.
                session['access_token'] = data.get('access_token')
                return redirect(url_for('listar_animais'))

            msg = data.get('msg', 'Credenciais inválidas.')
            flash(msg, "danger")
            return render_template('login.html')
        except requests.exceptions.RequestException as e:

            flash("Erro ao conectar a API.", "danger")
            print('log: login_erro:', e)
            return render_template('login.html')
    return render_template("login.html")


@app.route('/logout')
@login_required
def logout():
    """Remove o token da sessão do usuário e desloga."""
    session.clear()
    return redirect(url_for('dashboard_ong'))


@app.route("/post_ong", methods=["GET", "POST"])
def cadastrar_ong():
    if request.method == 'POST':

        cnpj = request.form.get("form-cnpj")
        senha = request.form.get("form-senha")

        if not cnpj:
            flash("CNPJ obrigatório", 'error')
            return redirect(url_for("cadastrar_ong"))

        if not senha:
            flash("Senha obrigatório", 'error')
            return redirect(url_for("cadastrar_ong"))

        # chamar a funcao
        cnpj_existe = post_verificar_cnpj(cnpj=cnpj)
        # verificar se ja existe usuario com o mesmo cnpj
        if cnpj_existe["cnpj_existente"]:
            flash("CNPJ existente", 'error')
            return redirect(url_for("cadastrar_ong"))

        # api de CNPJ
        cnpj_ativo = get_cnpj(cnpj=cnpj)
        print(cnpj_ativo)
        if cnpj_ativo["estabelecimento"]["situacao_cadastral"] != "Ativa":
            flash("CNPJ existente", 'error')
            return redirect(url_for("cadastrar_ong"))

        nome_completo = cnpj_ativo["razao_social"]
        nome_fantasia = cnpj_ativo["estabeleciemnto"]["nome_fantasia"]
        estado = cnpj_ativo["estabelecimento"]["estado"]["nome"]
        cidade = cnpj_ativo["estabelecimento"]["cidade"]["nome"]

        try:
            new_ong = post_ong(
                nome_completo=nome_completo,
                nome_fantasia=nome_fantasia,
                cnpj=cnpj,
                estado=estado,
                cidade=cidade,
                senha=senha
            )

            if new_ong.status_code == 201:
                flash("ONG cadastrada com sucesso", 'success')
                return redirect(url_for("login_ong"))
            else:
                flash("Tente Novamente", 'error')
                return redirect(url_for("cadastrar_ong"))
        except Exception as e:
            print(e)
            return redirect(url_for("login_ong"))
    return render_template("cadastro_ong.html")


@app.route("/login_da_ong", methods=["GET", "POST"])
def login_ong():
    if request.method == 'POST':
        cnpj = request.form.get('form_cnpj')
        senha = request.form.get('form_senha')
        if not cnpj:
            flash("CNPJ obrigatório", 'error')
            return redirect(url_for("login_ong"))
        if not senha:
            flash("Senha obrigatório", 'error')
            return redirect(url_for("login_ong"))

        cnpj_verificado = post_verificar_cnpj(cnpj)
        print(cnpj_verificado)
        if cnpj_verificado["cnpj_existente"] == True:  # se encontrou o usuario pelo email
            print(cnpj_verificado)
            login_ong = post_login_ong(cnpj=cnpj, senha=senha)
            print('log', login_ong)
            if login_ong.status_code == 200:
                data = login_ong.json()
                print(data)
                session['access_token'] = data.get('access_token')
                print(session)
                # return redirect(url_for('cadastrar_ong'))

                return redirect(url_for("dashboard_ong"))
            else:
                flash("Senha incorreta", "error")
        else:
            return redirect(url_for('login_ong'))
    return render_template('login_ong.html')


@app.route("/animal_post", methods=["GET", "POST"])
@login_required
def cadastro_animal():
    if request.method == 'POST':
        print("qwe")
        nome = request.form.get("form-nome")
        porte = request.form.get("form-porte")
        print(porte)
        sexo = request.form.get("sexo")
        raca = request.form.get("form-raca")
        idade = request.form.get("form-idade")
        categoria = request.form.get("form-categoria")

        #imagem
        imagem =  request.files.get('imagem')

        if not nome:
            print("nome")
            flash("Nome obrigatório", 'error')
            return redirect(url_for("cadastro_animal"))
        if not porte:
            print("porte")
            flash("Porte obrigatório", 'error')
            return redirect(url_for("cadastro_animal"))
        if not sexo:
            print("sexo")
            flash("Sexo obrigatório", 'error')
            return redirect(url_for("cadastro_animal"))
        if not raca:
            print("raca")
            flash("Raça obrigatório", 'error')
            return redirect(url_for("cadastro_animal"))
        if not idade:
            print('idade')
            flash("Idade obrigatório", 'error')
            return redirect(url_for("cadastro_animal"))
        if not categoria:
            print('categoria')
            flash("Categoria obrigatória", 'error')
            return redirect(url_for("cadastro_animal"))

        if imagem:
            if not extensao_permitida(imagem.filename):
                flash("formato inválido. Use PNJ, JPG, JPRG ou WEBP", "danger")
                return redirect(url_for("cadastro_animal"))
        else:
            flash("Adicione uma foto", "danger")
            return redirect(url_for("cadastro_animal"))

        try:
            new_animal = post_animal(
                nome=nome,
                categoria=categoria,
                porte=porte,
                sexo=sexo,
                raca=raca,
                idade=idade,
                id_ong=g.current_user["id"],
            )

            if new_animal.status_code == 201:
                id_animal = new_animal.json()["novo_animal"]
                # subir imagem no cloud
                nome_padrao = f'animal_{id_animal}'
                # upload cloudnary
                print(imagem)
                resultado = cloudinary.uploader.upload(
                    file=imagem,
                    folder='animais',
                    public_id=nome_padrao,
                    resource_type='image',
                    overwrite=True
                )
                # atualizar URL da imagem
                animal = api_post(f"/animal/imagem/{id_animal}", {
                    "imagem_url": resultado.get("secure_url"),
                    "nome_imagem": nome_padrao,
                })

                if animal.status_code == 201:
                    flash("Animal cadastrado com sucesso", 'success')
                    return redirect(url_for("listar_animais_ong"))
                else:
                    flash("Tente Novamente", 'error')
                    print("hhk", animal.status_code)
                    return redirect(url_for("cadastro_animal"))
            else:
                flash("Tente Novamente", 'error')
                print("hhk", new_animal.status_code)
                return redirect(url_for("cadastro_animal"))
        except Exception as e:
            print(f"Erro cadastrar: {e}")
            flash("Tente Novamente", 'error')
            return redirect(url_for("cadastro_animal"))
    return render_template("cadastro_animal.html")


@app.route("/ongs")
@login_required
def listar_ong():
    return render_template("voluntariar.html", ong_on=g.current_user)


@app.route("/animais", methods=["GET"])
@login_required
def listar_animais():
    animais = get_animais()
    return render_template("adotar.html", animais=animais, user_on=g.current_user)


@app.route("/animais/ong", methods=["GET"])
@login_required
def listar_animais_ong():
    animais = get_animais_ong(g.current_user['id'])
    return render_template("ver_animais.html", animais=animais, ong_on=g.current_user)


@app.route("/animal/adotar/<id_animal>", methods=["GET"])
@login_required
def adotar_animal(id_animal):
    animal = get_animal(id_animal)

    return render_template("detalhes_animal.html", animal=animal["animal"], ong = animal["ong"], user_on=g.current_user)


@app.route("/denuncia_post", methods=["GET", "POST"])
def criar_denuncia_anonima():
    if request.method == 'POST':
        descricao = request.form.get("form-descricao")
        urgencia = request.form.get("form-urgencia")
        estado = request.form.get("form-estado")
        cidade = request.form.get("form-cidade")

        if not descricao:
            flash("Descrição obrigatório", 'error')
            return redirect(url_for("criar_denuncia_anonima"))
        print("DESCRICAO")
        if not estado:
            flash("estado obrigatório", 'error')
            return redirect(url_for("criar_denuncia_anonima"))
        print("ESTADO")

        # fazer um if na urgencia para quando vier none colocar false e se nao colocar true
        if urgencia is None:
            urgencia = "Não"
        else:
            urgencia = "Sim"

        try:
            new_denuncia = post_denuncia(descricao=descricao, urgencia=urgencia, estado=estado, cidade=cidade)

            if new_denuncia.status_code == 201:
                flash("Denuncia cadastrada com sucesso", 'success')
                return redirect(url_for("listar_animais"))
            else:
                flash("Tente Novamente", 'error')
                return redirect(url_for("criar_denuncia_anonima"))
        except Exception as e:
            print(e)
            return redirect(url_for("listar_animais"))
    return render_template("denuncia_anonima.html", user_on=g.current_user)


@app.route("/denuncias/<estado>/<cidade>", methods=["GET"])
@login_required
def listar_denuncia_anonima(estado, cidade):
    ong_detalhe = get_ong(id_ong=g.current_user['id'])
    if ong_detalhe.status_code == 200:
        ong = ong_detalhe.json()["ong"]
        if cidade == "0":
            denuncias = get_denuncia(estado=estado).json()
        elif estado == "0":
            cidade = "0"
            denuncias = get_denuncia().json()
        else:
            denuncias = get_denuncia(ong["estado"], ong["cidade"]).json()
    else:
        denuncias = []

        print(denuncias)

    return render_template("ver_denuncias.html", denuncias=denuncias, cidade=cidade, estado=estado, ong=ong_detalhe.json()["ong"])

@app.route("/denuncias/<id_denuncia>/resolver", methods=["POST"])
@login_required
def resolver_denuncia(id_denuncia):
    id_ong = 0
    denuncia = get_denuncia(id_denuncia)
    if denuncia.status_code == 200:
        id_ong = request.form.get("form-id-ong")
        acao = request.form.get("form-acao")

        dados = {
            "id_ong": id_ong,
            "descricao_acao": acao,
        }

        resolucao = api_post(f"/denuncia/resolver/{id_denuncia}", dados)

        if resolucao.status_code == 200:
            flash(resolucao.json()["msg"], "success")
            return redirect(url_for("listar_denuncia_anonima", estado=0, cidade=id_ong))
        else:
            flash(resolucao.json()["msg"], "error")
            return redirect(url_for("listar_denuncia_anonima", estado=0, cidade=id_ong))

    return redirect(url_for("listar_denuncia_anonima", estado=0, cidade=id_ong))

@app.route('/animal/<id_animal>', methods=[ 'POST'])
def excluir_animal(id_animal):
    animal = post_excluir_animal(id_animal)
    if animal.status_code == 200:
        flash(animal.json()["msg"], "success")
        return redirect(url_for("listar_animais_ong"))
    flash(animal.json()["msg"], "error")
    return redirect(url_for("listar_animais_ong"))


@app.route('/edit_animal/<id_animal>', methods=['GET', 'POST'])
def edit_animal(id_animal):
    animal = get_animal(id_animal)

    if request.method == 'POST':
        nome = request.form.get("form-nome")
        porte = request.form.get("form-porte")
        categoria = request.form.get("form-categoria")
        raca = request.form.get("form-raca")
        idade = request.form.get("form-idade")
        sexo = request.form.get("sexo")
        imagem = request.files.get("imagem")

        if not nome or not categoria or not raca or not idade or not sexo or not porte:
            flash("Digite em todos os campos para Editar o Animal", "danger")
            return redirect(url_for("edit_animal", id_animal=id_animal))
        try:
            # subir imagem no cloud
            if imagem:
                nome_padrao = f'animal_{id_animal}'
                # upload cloudnary
                resultado = cloudinary.uploader.upload(
                    file=imagem,
                    folder='animais',
                    public_id=nome_padrao,
                    resource_type='image',
                    overwrite=True
                )

                # atualizar URL da imagem
                animal = api_post(f"/animal/imagem/{id_animal}", {
                    "imagem_url": resultado.get("secure_url"),
                    "nome_imagem": nome_padrao,
                })

                if animal.status_code == 201:
                    flash("Animal editado com sucesso", 'success')
                    return redirect(url_for("listar_animais_ong"))
                else:
                    flash("Tente Novamente", 'error')
                    print("hhk", animal.status_code)
                    return redirect(url_for("cadastro_animal"))

            pue1 = put_animal(
                nome=nome,
                categoria=categoria,
                raca=raca,
                sexo=sexo,
                idade=idade,
                porte=porte,
                id_animal=id_animal
            )

            flash(pue1['msg'], pue1["status"])
            return redirect(url_for("listar_animais_ong"))
        except Exception as e:
            print(e)
            flash(f"Falha interna no sistema (Erro: {e}). Tente novamente mais tarde.", "warning")
            return redirect(url_for("edit_animal", id_animal=id_animal))

    return render_template("editar.html", animal=animal["animal"])



if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5007)
