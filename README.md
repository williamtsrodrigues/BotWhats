# Bot de WhatsApp — Menu Simples

Bot que responde automaticamente sobre produtos, preços e horário de
funcionamento, baseado em palavras-chave (sem IA, 100% previsível).

## Estrutura
- `app.py` — lógica do bot e rotas do webhook
- `negocio.py` — **edite aqui** seus produtos, preços, nome e horário
- `.env.example` — modelo das variáveis de ambiente
- `requirements.txt` — dependências

## 1. Instalar dependências
```bash
pip install -r requirements.txt
```

## 2. Configurar variáveis de ambiente
Renomeie `.env.example` para `.env` e preencha com seus dados reais do
painel da Meta (Meta for Developers > seu App > WhatsApp > Configuração da API):

```
WHATSAPP_TOKEN=...
PHONE_NUMBER_ID=...
VERIFY_TOKEN=qualquer_palavra_que_voce_escolher
```

> ⚠️ Se você está usando o **token temporário** do painel, ele expira em
> 24h. Para produção, gere um token permanente (System User Token).

## 3. Rodar localmente
```bash
python app.py
```
O servidor sobe em `http://localhost:5000`.

## 4. Expor com ngrok (para testes)
```bash
ngrok http 5000
```
Copie a URL `https://....ngrok-free.app`.

## 5. Configurar o Webhook no painel da Meta
- Vá em WhatsApp > Configuração > Webhook
- URL de callback: `https://SEU_NGROK.ngrok-free.app/webhook`
- Verify Token: o mesmo que você colocou no `.env`
- Clique em "Verificar e salvar"
- Inscreva-se no campo `messages`

## 6. Editar produtos/preços/horário
Abra `negocio.py` e edite o dicionário `PRODUTOS` e a variável
`HORARIO_FUNCIONAMENTO`. Não precisa mexer em mais nada.

## 7. Testar
Mande "oi" para o número do WhatsApp Business conectado ao app.
O bot deve responder com o menu. Digite 1, 2 ou 3 para navegar.

## Problemas comuns
- **Mensagem chega no terminal mas bot não responde** → confira o
  `response.text` impresso no terminal; geralmente é token expirado (401)
  ou número de destino fora da lista de testes (403).
- **Webhook não verifica na Meta** → confira se o `VERIFY_TOKEN` do
  `.env` é IDÊNTICO ao que você digitou no painel da Meta.
