import requests
from flask import g, session
import os
from dotenv import load_dotenv

load_dotenv()

url = os.getenv("API_BASE_URL")

url_cnpj = "https://publica.cnpj.ws"

def get_headers():
    token = session.get('access_token')
    if token:
        return {'Authorization': f'Bearer {token}'}
    return {}

def api_post(endpoint, payload):
    """
        Metodo genérico para requisições POST para a API.
    """
    url_ = f"{url}{endpoint}"

    try:
        # timeout=10: Se a API não responder em 10 segundos, cancela!
        resposta = requests.post(url_, json=payload, headers=get_headers(),timeout=5)
        print(f"rota:{endpoint} - status_code:{resposta}")
        return resposta
    # Captura QUALQUER erro de rede (Sem internet, API caiu, Timeout)
    except requests.exceptions.RequestException as e:
        print(f"Erro de comunicação com a API [POST {endpoint}]: {e}")
        return None  # Retorna Nulo de forma silenciosa para o app.py tratar

def api_get(endpoint):
    """
        Método genérico para requisições GET para a API.
    """
    url_ = f"{url}{endpoint}"
    try:
        return requests.get(url_, headers=get_headers(), timeout=2)
    except requests.exceptions.RequestException as e:
        print(f"Erro de comunicação com a API [GET {endpoint}]:{e}")
        return None


def post_animal(nome,categoria, porte, sexo, raca, idade, id_ong):
    dados_animal = {
        "nome": nome,
        "id_ong": int(id_ong),
        "categoria": categoria,
        "porte": porte,
        "sexo": sexo,
        "raca": raca,
        "idade": idade
    }
    return api_post("/animal_post", dados_animal)

def post_denuncia(descricao, urgencia, estado, cidade):
    url_ = f"{url}/denuncia_post"
    dados_denuncia = {
        "descricao": descricao,
        "urgencia": urgencia,
        "estado": estado,
        "cidade": cidade
    }

    dados = requests.post(url_, json=dados_denuncia)
    return dados

def post_usuario(nome, senha, email):
    url_ = f"{url}/post_usuario"
    dados_usuario = {
        "nome": nome,
        "email": email,
        "senha": senha
    }
    dados = requests.post(url_, json=dados_usuario)
    return dados

def post_login_usuario(email, senha):
    url_ = f"{url}/login_do_usuario"
    dados_usuario = {
        "email": email,
        "senha": senha
    }
    dados = requests.post(url_, json=dados_usuario)
    return dados

def post_ong(nome_completo, nome_fantasia, cnpj, estado, cidade, senha):
    url_ = f"{url}/post_ong"
    dados_usuario = {
        "nome": nome_completo,
        "nome_fantasia": nome_fantasia,
        "cnpj": cnpj,
        "estado": estado,
        "cidade": cidade,
        "senha": senha
    }
    dados = requests.post(url_, json=dados_usuario)
    return dados

def get_ong(id_ong):
    ong = api_get(f"/ong/{id_ong}")
    return ong

def post_login_ong(cnpj, senha):
    url_ = f"{url}/login_da_ong"
    dados_usuario = {
        "cnpj": cnpj,
        "senha": senha
    }
    dados = requests.post(url_, json=dados_usuario)
    print(dados)
    return dados

def post_verificar_email(email):
    url_ = f"{url}/verificar_email"
    dados = {
        "email": email
    }
    dados = requests.post(url_, json=dados)
    return dados.json()

def post_verificar_cnpj(cnpj):
    url_ = f"{url}/verificar_cnpj"
    dados = {
        "cnpj": cnpj
    }
    dados = requests.post(url_, json=dados)
    return dados.json()


def get_animais():
    url_ = f"{url}/animal_get"

    dados = requests.get(url_)
    return dados.json()

def get_animais_ong(id_ong):
    url_ = f"{url}/animais/ong/{id_ong}"

    dados = requests.get(url_)
    return dados.json()

def get_animais_adotados(id_ong):
    url_ = f"{url}/animais/adotados/{id_ong}"

    dados = requests.get(url_)
    return dados.json()

def get_animais_disponiveis(id_ong):
    url_ = f"{url}/animais/disponiveis/{id_ong}"

    dados = requests.get(url_)
    return dados.json()

def get_animal(id_animal):
    url_ = f"/animal/{id_animal}"
    dados = api_get(url_)

    if dados.status_code == 200:
        print(dados.json())
        return dados.json()
    return None

def get_denuncia(estado=None, cidade=None):
    print(f"routes: {estado}, {cidade}")
    if cidade is None and estado != None:
        url_ = f"/denuncias/{estado}"
    elif estado is None:
        url_ = f"/denuncias"
    else:
        url_ = f"/denuncias/{estado}/{cidade}"

    print(url_)

    return api_get(url_)

def get_cnpj(cnpj):
    # 1 - Definir o endpoint que vai ser consumido
    url_ = f"{url_cnpj}/cnpj/{cnpj}"

    # 2 - Fazer a requisição (pedindo os dados)
    dados = requests.get(url_)

    # 3 - Retornar os dados
    return dados.json()

def put_animal(nome,porte,sexo,raca,idade,categoria,id_animal):


    dados_animal = {
        "nome": nome,
        "porte": porte,
        "sexo": sexo,
        "raca": raca,
        "idade": idade,
        "categoria": categoria,
    }

    dados = api_post(f"/put_animal/{id_animal}", dados_animal)
    return dados.json()


def post_excluir_animal(id_animal):
    dados = api_post(f"/animal/excluir/{id_animal}", None)
    return dados