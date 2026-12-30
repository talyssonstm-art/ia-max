import json
import os
import sys
import threading
import webbrowser
from urllib.parse import urlparse, parse_qs
from http.server import HTTPServer, BaseHTTPRequestHandler
from analisador import analisar_codigo
from corretor import corrigir_codigo
from explicador import gerar_explicacao
from analisador_web import analisar_javascript, analisar_html, analisar_css
from banco import (
    iniciar_banco,
    cadastrar_usuario,
    autenticar_usuario,
    obter_usuario_por_token,
    encerrar_sessao,
    salvar_analise_usuario,
    listar_analises_usuario,
    limpar_analises_usuario,
    ativar_plano_usuario,
)
from pagamentos import criar_link_pagamento, consultar_pagamento

def responder_chat(pergunta):
    texto = pergunta.lower().strip()

    if any(p in texto for p in ["oi", "olá", "ola", "bom dia", "boa tarde", "boa noite"]):
        return "Olá! Sou a IA MAX. Pode me perguntar sobre Python, JS, HTML ou CSS, ou enviar um código abaixo!"

    if "for" in texto or "laço" in texto or "laco" in texto:
        return (
            "Exemplo de laço 'for' em Python:\n"
            "frutas = ['maçã', 'banana', 'uva']\n"
            "for fruta in frutas:\n"
            "    print(fruta)\n\n"
            "Dica: não esqueça os dois-pontos (:) e os 4 espaços na linha seguinte."
        )

    if "lista" in texto:
        return (
            "Em Python, listas guardam vários valores entre colchetes:\n"
            "numeros = [10, 20, 30]\n"
            "numeros.append(40)\n"
            "print(numeros)"
        )

    if "dicionario" in texto or "dicionário" in texto:
        return (
            "Em Python, dicionários guardam chave e valor:\n"
            "pessoa = {'nome': 'Carlos', 'idade': 25}\n"
            "print(pessoa['nome'])"
        )

    if "funcao" in texto or "função" in texto or "def" in texto:
        return (
            "Para criar uma função em Python:\n"
            "def saudacao(nome):\n"
            "    return f'Olá, {nome}!'\n\n"
            "print(saudacao('Carlos'))"
        )

    if "if" in texto or "condição" in texto or "condicao" in texto:
        return (
            "Exemplo de 'if' em Python:\n"
            "idade = 20\n"
            "if idade >= 18:\n"
            "    print('Maior de idade')\n"
            "else:\n"
            "    print('Menor de idade')"
        )

    if "html" in texto:
        return "HTML estrutura páginas web usando tags como <h1>Título</h1>, <p>Texto</p> e <button>Botão</button>."

    if "css" in texto:
        return "CSS estiliza páginas HTML. Exemplo:\nbody {\n    background: #101827;\n    color: white;\n}"

    if "javascript" in texto or "js" in texto:
        return "JavaScript cria interatividade na web. Use 'const' ou 'let', '===' para comparar e 'console.log()' para testar."

    return (
        f"Recebi sua pergunta: '{pergunta}'. "
        "Tente me perguntar sobre: for, lista, dicionário, função, if, HTML, CSS ou JavaScript!"
    )

class ServidorIAMax(BaseHTTPRequestHandler):
    def _enviar_json(self, dados, status=200):
        resposta = json.dumps(dados, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(resposta)))
        self.end_headers()
        self.wfile.write(resposta)

    def _usuario_atual(self):
        token = self.headers.get("Authorization", "").replace("Bearer ", "").strip()
        return obter_usuario_por_token(token)

    def do_GET(self):
        caminho = urlparse(self.path).path

        if caminho in ("/", "/index2.html"):
            base_dir = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
            caminho_html = os.path.join(base_dir, "index2.html")
            if not os.path.exists(caminho_html):
                caminho_html = "index2.html"

            if os.path.exists(caminho_html):
                with open(caminho_html, "rb") as f:
                    conteudo = f.read()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(conteudo)))
                self.end_headers()
                self.wfile.write(conteudo)
            else:
                self.send_error(404, "Arquivo index2.html nao encontrado.")

        elif caminho == "/perfil":
            usuario = self._usuario_atual()
            if not usuario:
                self._enviar_json({"erro": "Não autenticado"}, status=401)
                return
            self._enviar_json({"usuario": usuario})

        elif caminho == "/historico":
            usuario = self._usuario_atual()
            if not usuario:
                self._enviar_json({"erro": "Não autenticado"}, status=401)
                return
            self._enviar_json({"analises": listar_analises_usuario(usuario["id"])})

        else:
            self.send_error(404, "Pagina nao encontrada.")

    def do_POST(self):
        url_info = urlparse(self.path)
        caminho = url_info.path
        params = parse_qs(url_info.query)

        tamanho = int(self.headers.get("Content-Length", 0))
        corpo = self.rfile.read(tamanho).decode("utf-8")
        dados = json.loads(corpo) if corpo else {}

        if caminho == "/webhook-mercadopago":
            payment_id = None
            if "data" in dados and isinstance(dados["data"], dict):
                payment_id = dados["data"].get("id")
            if not payment_id and "data.id" in params:
                payment_id = params["data.id"].pop(0)
            if not payment_id and "id" in params:
                payment_id = params["id"].pop(0)

            if payment_id:
                pagamento = consultar_pagamento(payment_id)
                if pagamento and pagamento.get("status") == "approved":
                    ref = pagamento.get("external_reference")
                    if ref and str(ref).isdigit():
                        ativar_plano_usuario(int(ref), dias=30)

            self._enviar_json({"recebido": True}, status=200)
            return

        if caminho == "/cadastro":
            ok, msg = cadastrar_usuario(
                dados.get("nome", ""),
                dados.get("email", ""),
                dados.get("senha", "")
            )
            self._enviar_json({"ok": ok, "mensagem": msg}, status=200 if ok else 400)
            return

        if caminho == "/login":
            usuario, msg = autenticar_usuario(
                dados.get("email", ""),
                dados.get("senha", "")
            )
            if not usuario:
                self._enviar_json({"ok": False, "mensagem": msg}, status=401)
                return
            self._enviar_json({"ok": True, "mensagem": msg, "usuario": usuario})
            return

        if caminho == "/logout":
            token = self.headers.get("Authorization", "").replace("Bearer ", "").strip()
            encerrar_sessao(token)
            self._enviar_json({"ok": True})
            return

        usuario = self._usuario_atual()
        if not usuario:
            self._enviar_json({"erro": "Faça login para continuar."}, status=401)
            return

        if caminho == "/criar-assinatura":
            link, msg = criar_link_pagamento(
                usuario["id"],
                usuario["email"],
                valor=29.90,
                titulo="Assinatura IA MAX - Acesso Completo 30 dias"
            )
            if not link:
                self._enviar_json({"ok": False, "mensagem": msg}, status=400)
                return
            self._enviar_json({"ok": True, "link": link})
            return

        if not usuario["plano_ativo"]:
            self._enviar_json({"erro": "Assinatura inativa. Ative seu plano para usar a IA MAX."}, status=403)
            return

        if caminho == "/chat":
            pergunta = dados.get("pergunta", "")
            self._enviar_json({"resposta": responder_chat(pergunta)})

        elif caminho == "/analisar":
            codigo = dados.get("codigo", "")
            linguagem = dados.get("linguagem", "python").lower()

            if linguagem == "python":
                diagnostico = analisar_codigo(codigo)
                codigo_corrigido = corrigir_codigo(codigo, diagnostico)
                explicacao = gerar_explicacao(diagnostico)
            elif linguagem == "javascript":
                codigo_corrigido, explicacao = analisar_javascript(codigo)
            elif linguagem == "html":
                codigo_corrigido, explicacao = analisar_html(codigo)
            elif linguagem == "css":
                codigo_corrigido, explicacao = analisar_css(codigo)
            else:
                codigo_corrigido = codigo
                explicacao = "Linguagem não suportada."

            salvar_analise_usuario(usuario["id"], linguagem, codigo, explicacao)

            self._enviar_json({
                "codigo_corrigido": codigo_corrigido,
                "explicacao": explicacao,
            })

        elif caminho == "/limpar-historico":
            limpar_analises_usuario(usuario["id"])
            self._enviar_json({"ok": True})

        else:
            self.send_error(404, "Rota nao encontrada.")

if __name__ == "__main__":
    iniciar_banco()
    porta = int(os.environ.get("PORT", 8084))
    em_nuvem = "PORT" in os.environ

    print(f"\n===== IA MAX COMERCIAL ATIVA NA PORTA {porta} =====")
    if not em_nuvem:
        print(f"Acesse no navegador: http://127.0.0.1:{porta}\n")
        threading.Timer(1.0, lambda: webbrowser.open(f"http://127.0.0.1:{porta}")).start()

    HTTPServer(("0.0.0.0", porta), ServidorIAMax).serve_forever()
