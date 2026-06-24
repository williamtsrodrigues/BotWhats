import os
import requests
from flask import Flask, request, jsonify, render_template, redirect, url_for
from dotenv import load_dotenv
from datetime import datetime
from collections import defaultdict

from negocio import NOME_NEGOCIO, PRODUTOS, HORARIO_FUNCIONAMENTO, FRASES_HUMANO, MENSAGEM_TRANSFERENCIA

load_dotenv()

app = Flask(__name__)

TOKEN = os.getenv("WHATSAPP_TOKEN")
PHONE_NUMBER_ID = os.getenv("PHONE_NUMBER_ID")
VERIFY_TOKEN = os.getenv("VERIFY_TOKEN")

# Histórico em memória: { numero: [ {origem, mensagem, horario} ] }
historico = defaultdict(list)

# Números aguardando atendente humano
aguardando_humano = set()


def salvar_mensagem(numero: str, origem: str, texto: str):
    historico[numero].append({
        "origem": origem,
        "mensagem": texto,
        "horario": datetime.now().strftime("%H:%M")
    })


@app.route("/", methods=["GET"])
def index():
    return f"Bot do {NOME_NEGOCIO} está online!", 200


@app.route("/webhook", methods=["GET"])
def verificar_webhook():
    mode = request.args.get("hub.mode")
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")
    if mode == "subscribe" and token == VERIFY_TOKEN:
        print("Webhook verificado com sucesso!")
        return challenge, 200
    return "Forbidden", 403


@app.route("/webhook", methods=["POST"])
def receber_mensagem():
    body = request.get_json(silent=True) or {}

    try:
        entry = body.get("entry", [{}])[0]
        change = entry.get("changes", [{}])[0]
        value = change.get("value", {})
        mensagens = value.get("messages")

        if mensagens:
            mensagem = mensagens[0]
            user_phone = mensagem["from"]
            texto = mensagem.get("text", {}).get("body", "")

            print(f"Mensagem de {user_phone}: {texto}")
            salvar_mensagem(user_phone, "Cliente", texto)

            if user_phone in aguardando_humano:
                print(f"{user_phone} aguardando atendente.")
                return jsonify({"status": "ok"}), 200

            resposta = montar_resposta(user_phone, texto)
            salvar_mensagem(user_phone, "Bot", resposta)
            enviar_mensagem(user_phone, resposta)

    except Exception as e:
        print(f"Erro ao processar mensagem: {e}")

    return jsonify({"status": "ok"}), 200


# ---------------------------------------------------
# PAINEL
# ---------------------------------------------------
@app.route("/painel")
def painel():
    selecionado = request.args.get("cliente")
    clientes = [{"cliente_numero": num} for num in historico.keys()]
    mensagens = historico.get(selecionado, []) if selecionado else []

    return render_template(
        "painel.html",
        clientes=clientes,
        mensagens=mensagens,
        selecionado=selecionado,
        nome_negocio=NOME_NEGOCIO,
        aguardando_humano=aguardando_humano,
    )


@app.route("/enviar_manual", methods=["POST"])
def enviar_manual():
    numero = request.form.get("numero")
    mensagem = request.form.get("mensagem", "").strip()
    if numero and mensagem:
        salvar_mensagem(numero, "Atendente", mensagem)
        enviar_mensagem(numero, mensagem)
    return redirect(url_for("painel", cliente=numero))


@app.route("/retomar_bot", methods=["POST"])
def retomar_bot():
    numero = request.form.get("numero")
    if numero in aguardando_humano:
        aguardando_humano.remove(numero)
    return redirect(url_for("painel", cliente=numero))


# ---------------------------------------------------
# LÓGICA DE RESPOSTA
# ---------------------------------------------------
def montar_resposta(user_phone: str, texto: str) -> str:
    texto_lower = texto.lower().strip()

    for frase in FRASES_HUMANO:
        if frase in texto_lower:
            aguardando_humano.add(user_phone)
            return MENSAGEM_TRANSFERENCIA

    if texto_lower in ["4"]:
        aguardando_humano.add(user_phone)
        return MENSAGEM_TRANSFERENCIA

    saudacoes = ["oi", "olá", "ola", "bom dia", "boa tarde", "boa noite",
                 "menu", "ajuda", "começar", "comecar", "0"]
    if texto_lower in saudacoes:
        return menu_principal()

    if texto_lower in ["1", "produtos", "produto", "cardápio", "cardapio"]:
        return listar_produtos()

    if texto_lower in ["2", "preço", "preco", "preços", "precos",
                       "valor", "valores", "quanto custa"]:
        return listar_produtos()

    if texto_lower in ["3", "horário", "horario", "horários", "horarios",
                       "funcionamento", "aberto", "que horas"]:
        return HORARIO_FUNCIONAMENTO

    return "Desculpa, não entendi 🙏\n\n" + menu_principal()


def menu_principal() -> str:
    return (
        f"Olá! Bem-vindo(a) à *{NOME_NEGOCIO}* 👋\n\n"
        "Escolha uma opção digitando o número:\n\n"
        "1️⃣ Produtos e Serviços\n"
        "2️⃣ Horários Disponíveis\n"
        "3️⃣ Falar com Atendente\n"
        "4️⃣ Local\n\n"
        "Você também pode só escrever o que precisa 😉"
    )


def listar_produtos() -> str:
    linhas = ["🛍️ *Nossos produtos:*\n"]
    for nome, preco in PRODUTOS.items():
        preco_formatado = f"{preco:.2f}".replace(".", ",")
        linhas.append(f"• {nome} — R$ {preco_formatado}")
    return "\n".join(linhas)


def enviar_mensagem(to_phone: str, texto: str):
    url = f"https://graph.facebook.com/v20.0/{PHONE_NUMBER_ID}/messages"
    headers = {
        "Authorization": f"Bearer {TOKEN}",
        "Content-Type": "application/json",
    }
    payload = {
        "messaging_product": "whatsapp",
        "to": to_phone,
        "type": "text",
        "text": {"body": texto},
    }
    response = requests.post(url, json=payload, headers=headers)
    if response.status_code == 200:
        print(f"Resposta enviada para {to_phone}")
    else:
        print(f"Falha ao enviar: {response.status_code} — {response.text}")


if __name__ == "__main__":
    app.run(port=5000, debug=True)