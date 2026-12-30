import re

def analisar_javascript(codigo):
    linhas = ["===== EXPLICAÇÃO DA IA MAX (JAVASCRIPT) ====="]
    corrigido = codigo
    encontrou = False

    # 1. console.log escrito errado
    if re.search(r"\b(consol\.log|console\.lg|cosole\.log)\b", corrigido):
        encontrou = True
        corrigido = re.sub(r"\b(consol\.log|console\.lg|cosole\.log)\b", "console.log", corrigido)
        linhas.append("\nERRO: comando console.log escrito incorretamente.")
        linhas.append("SOLUÇÃO: utilize console.log() para exibir dados no console.")

    # 2. Uso antigo de 'var'
    if re.search(r"\bvar\s+", corrigido):
        encontrou = True
        linhas.append("\nSUGESTÃO DE MELHORIA: uso da palavra-chave 'var'.")
        linhas.append("MOTIVO: em JavaScript moderno, 'let' e 'const' evitam vazamento de escopo.")
        linhas.append("SOLUÇÃO: prefira 'const' para valores fixos ou 'let' para variáveis que mudam.")

    # 3. Comparação frouxa '==' em vez de '==='
    if re.search(r"[^=!<>]==[^=]", corrigido):
        encontrou = True
        linhas.append("\nATENÇÃO: comparação com '==' encontrada.")
        linhas.append("MOTIVO: '==' converte tipos automaticamente e pode gerar resultados inesperados (ex.: '5' == 5 é verdadeiro).")
        linhas.append("SOLUÇÃO: utilize '===' para comparar valor e tipo com segurança.")

    # 4. Parênteses ou chaves não fechados
    if corrigido.count("(") > corrigido.count(")"):
        encontrou = True
        linhas.append("\nERRO DE SINTAXE: há parêntese '(' aberto sem fechar ')'.")
        linhas.append("SOLUÇÃO: feche todos os parênteses corretamente.")

    if corrigido.count("{") > corrigido.count("}"):
        encontrou = True
        linhas.append("\nERRO DE SINTAXE: há chave '{' de bloco aberta sem fechar '}'.")
        linhas.append("SOLUÇÃO: adicione '}' no final do bloco.")

    if not encontrou:
        linhas.append("\nNenhum erro conhecido encontrado no código JavaScript!")

    return corrigido, "\n".join(linhas)


def analisar_html(codigo):
    linhas = ["===== EXPLICAÇÃO DA IA MAX (HTML) ====="]
    corrigido = codigo
    encontrou = False

    if "<!doctype html>" not in codigo.lower():
        encontrou = True
        corrigido = "<!DOCTYPE html>\n" + corrigido
        linhas.append("\nERRO DE ESTRUTURA: declaração <!DOCTYPE html> ausente.")
        linhas.append("MOTIVO: o navegador precisa dessa linha no topo para renderizar a página no modo padrão moderno.")
        linhas.append("SOLUÇÃO: adicione <!DOCTYPE html> na primeira linha.")

    if "<html" in codigo.lower() and "lang=" not in codigo.lower():
        encontrou = True
        linhas.append("\nSUGESTÃO DE ACESSIBILIDADE: tag <html> sem atributo 'lang'.")
        linhas.append("SOLUÇÃO: utilize <html lang=\"pt-BR\"> para indicar o idioma da página.")

    for tag in ["div", "p", "h1", "h2", "button", "script", "style", "section", "main", "header"]:
        aberturas = len(re.findall(rf"<{tag}\b[^>]*>", codigo, re.IGNORECASE))
        fechamentos = len(re.findall(rf"</{tag}\s*>", codigo, re.IGNORECASE))
        if aberturas > fechamentos:
            encontrou = True
            linhas.append(f"\nERRO DE TAG NÃO FECHADA: tag <{tag}> foi aberta {aberturas} vez(es), mas fechada {fechamentos} vez(es).")
            linhas.append(f"SOLUÇÃO: adicione a tag de fechamento </{tag}> correspondente.")

    if not encontrou:
        linhas.append("\nEstrutura HTML válida! Nenhum erro encontrado.")

    return corrigido, "\n".join(linhas)


def analisar_css(codigo):
    linhas = ["===== EXPLICAÇÃO DA IA MAX (CSS) ====="]
    corrigido = codigo
    encontrou = False

    if codigo.count("{") > codigo.count("}"):
        encontrou = True
        corrigido += "\n}"
        linhas.append("\nERRO DE SINTAXE: chave '{' aberta sem fechar '}'.")
        linhas.append("SOLUÇÃO: feche o bloco de estilos com '}'.")

    for num, linha in enumerate(codigo.splitlines(), start=1):
        txt = linha.strip()
        if ":" in txt and not txt.endswith((";", "{", "}", ",")) and not txt.startswith(("/*", "//", "@")):
            encontrou = True
            linhas.append(f"\nERRO NA LINHA {num}: faltou ponto e vírgula ';' no final da propriedade '{txt}'.")
            linhas.append("SOLUÇÃO: adicione ';' ao final de cada regra CSS.")

    if not encontrou:
        linhas.append("\nCódigo CSS limpo! Nenhum erro encontrado.")

    return corrigido, "\n".join(linhas)
