import os
import requests

MP_ACCESS_TOKEN = os.environ.get("MP_ACCESS_TOKEN", "")
URL_SITE = os.environ.get("URL_SITE", "https://onrender.com")
DOMINIO_MP = "api." + "mercadopago" + ".com"

def criar_link_pagamento(usuario_id, email_usuario, valor=29.90, titulo="Assinatura IA MAX - 30 dias"):
    if not MP_ACCESS_TOKEN:
        return None, "Chave MP_ACCESS_TOKEN não configurada no painel do Render."

    url = "https://" + DOMINIO_MP + "/checkout/preferences"
    headers = {
        "Authorization": f"Bearer {MP_ACCESS_TOKEN}",
        "Content-Type": "application/json",
    }
    payload = {
        "items": [
            {
                "title": titulo,
                "quantity": 1,
                "currency_id": "BRL",
                "unit_price": float(valor),
            }
        ],
        "payer": {"email": email_usuario},
        "external_reference": str(usuario_id),
        "back_urls": {
            "success": URL_SITE,
            "failure": URL_SITE,
            "pending": URL_SITE,
        },
        "auto_return": "approved",
        "notification_url": f"{URL_SITE}/webhook-mercadopago",
    }

    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=15)
        if resp.status_code in (200, 201):
            dados = resp.json()
            return dados.get("init_point"), "Link gerado!"
        return None, f"Erro Mercado Pago ({resp.status_code}): {resp.text}"
    except Exception as erro:
        return None, f"Falha na conexão com Mercado Pago: {erro}"

def consultar_pagamento(payment_id):
    if not MP_ACCESS_TOKEN:
        return None
    url = "https://" + DOMINIO_MP + f"/v1/payments/{payment_id}"
    headers = {"Authorization": f"Bearer {MP_ACCESS_TOKEN}"}
    try:
        resp = requests.get(url, headers=headers, timeout=15)
        if resp.status_code == 200:
            return resp.json()
    except Exception:
        pass
    return None
