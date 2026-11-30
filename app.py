from flask import Flask, request, render_template, flash, redirect, url_for

from routes.routes import (post_login_usuario, post_usuario, post_ong, post_animal, post_denuncia, get_denuncia,
                           get_animais, post_verificar_email, get_cnpj, post_verificar_cnpj, post_login_ong, get_animal,
                           get_animais_adotados, get_animais_disponiveis, get_animais_ong)

app = Flask(__name__)

# Definir a SENHA, em produção colocar em lugar SEGURO
app.config['SECRET_KEY'] = 'Segund@_ch@nc&'

global ong_on, user_on


@app.route('/')
def index():
    return render_template("home.html")


@app.route('/home')
def home():
    return render_template("home.html")


@app.route('/dashboard')
def dashboard_ong():
    global ong_on
    adotados = get_animais_adotados(ong_on["id"])
    disponiveis = get_animais_disponiveis(ong_on["id"])
    return render_template("dashboard_ong.html", ong_on=ong_on, adotados=len(adotados), disponiveis=len(disponiveis))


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

        email_verificado = post_verificar_email(email)
        # print('email',email_verificado)

        if email_verificado['email_existente'] == True:  # se encontrou o usuario pelo email
            # print(email_verificado)
            login_usuario = post_login_usuario(email=email, senha=senha)
            # print('login',login_usuario)
            if login_usuario.status_code == 200:
                print(login_usuario.json())
                global user_on
                user_on = login_usuario.json()["usuario"]
                return redirect(url_for("listar_animais"))
            else:
                flash("Senha incorreta", "error")
        else:
            return redirect(url_for('login_usuarios'))
    return render_template('login.html')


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
            login_usuario = post_login_ong(cnpj=cnpj, senha=senha)
            print('log', login_usuario)
            if login_usuario['msg'] == "ONG logada com sucesso":
                global ong_on
                ong_on = login_usuario['ong']
                print(f"id ong: {ong_on}")
                return redirect(url_for("dashboard_ong"))
            else:
                flash("Senha incorreta", "error")
        else:
            return redirect(url_for('login_ong'))
    return render_template('login_ong.html')


@app.route("/animal_post", methods=["GET", "POST"])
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

        try:
            global ong_on
            new_animal = post_animal(nome=nome, categoria=categoria, porte=porte, sexo=sexo, raca=raca, idade=idade,
                                     id_ong=ong_on["id"])

            if new_animal.status_code == 201:
                flash("Animal cadastrado com sucesso", 'success')
                return redirect(url_for("listar_animais_ong"))
            else:
                flash("Tente Novamente", 'error')
                print("hhk", new_animal.status_code)
                return redirect(url_for("cadastro_animal"))
        except Exception as e:
            print(f"Erro cadastrar: {e}")
            flash("Tente Novamente", 'error')
            return redirect(url_for("cadastro_animal"))
    return render_template("cadastro_animal.html")


@app.route("/animal_get", methods=["GET"])
def listar_animais():
    animais = get_animais()
    global user_on
    return render_template("adotar.html", animais=animais, user_on=user_on)


@app.route("/animais/ong", methods=["GET"])
def listar_animais_ong():
    global ong_on
    animais = get_animais_ong(ong_on["id"])
    return render_template("ver_animais.html", animais=animais, ong_on=ong_on)


@app.route("/animal/adotar/<id_animal>", methods=["GET"])
def adotar_animal(id_animal):
    animal = get_animal(id_animal)

    return render_template("detalhes_animal.html", animal=animal["animal"])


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
    global user_on
    return render_template("denuncia_anonima.html", user_on=user_on)


@app.route("/denuncias/<estado>/<cidade>", methods=["GET"])
def listar_denuncia_anonima(estado, cidade):
    global ong_on
    print(f"estado: {estado}, cidade: {cidade}")
    if cidade == "0":
        denuncia = get_denuncia(estado=estado)
    elif estado == "0":
        cidade = "0"
        denuncia = get_denuncia()
    else:
        denuncia = get_denuncia(ong_on["estado"], ong_on["cidade"])

    print(denuncia)

    return render_template("ver_denuncias.html", denuncias=denuncia, cidade=cidade, estado=estado, ong_on=ong_on)


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5002)
