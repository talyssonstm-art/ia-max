import re


def corrigir_codigo(codigo, diagnostico):
    codigo_corrigido = codigo

    # 1. Corrigir comando print
    codigo_corrigido = re.sub(
        r"\b(rint|prit|prnt)(?=\s*\()",
        "print",
        codigo_corrigido
    )

    # 2. Corrigir parênteses não fechados
    novas_linhas = []
    for linha in codigo_corrigido.splitlines():
        if linha.count("(") > linha.count(")"):
            linha += ")"
        novas_linhas.append(linha)
    codigo_corrigido = "\n".join(novas_linhas)

    # 3. Corrigir atributos incorretos de objetos
    for objeto, errado, correto in diagnostico["correcoes_atributos"]:
        codigo_corrigido = re.sub(
            r"(\b" + re.escape(objeto) + r"\s*\.\s*)" + re.escape(errado) + r"\b",
            lambda m: m.group(1) + correto,
            codigo_corrigido
        )

    # 4. Corrigir métodos incorretos de objetos
    for objeto, errado, correto in diagnostico["correcoes_metodos"]:
        codigo_corrigido = re.sub(
            r"(\b" + re.escape(objeto) + r"\s*\.\s*)" + re.escape(errado) + r"(?=\s*\()",
            lambda m: m.group(1) + correto,
            codigo_corrigido
        )

    # 5. Corrigir argumentos incorretos em métodos
    for objeto, metodo, errado, correto in diagnostico["correcoes_argumentos_metodos"]:
        codigo_corrigido = re.sub(
            r"(\b" + re.escape(objeto) +
            r"\s*\.\s*" + re.escape(metodo) +
            r"\s*\([^)]*)\b" + re.escape(errado) + r"(?=\s*=)",
            lambda m: m.group(1) + correto,
            codigo_corrigido
        )

    # 6. Corrigir argumentos incorretos em funções comuns
    for funcao, errado, correto in diagnostico["correcoes_argumentos_funcoes"]:
        codigo_corrigido = re.sub(
            r"(\b" + re.escape(funcao) +
            r"\s*\([^)]*)\b" + re.escape(errado) + r"(?=\s*=)",
            lambda m: m.group(1) + correto,
            codigo_corrigido
        )

    # 7. Corrigir chaves incorretas de dicionários
    for _, errado, correto in diagnostico["correcoes_chaves"]:
        codigo_corrigido = re.sub(
            r'(\[\s*")' + re.escape(errado) + r'("\s*\])',
            lambda m: m.group(1) + correto + m.group(2),
            codigo_corrigido
        )
        codigo_corrigido = re.sub(
            r"(\[\s*')" + re.escape(errado) + r"('\s*\])",
            lambda m: m.group(1) + correto + m.group(2),
            codigo_corrigido
        )

    # 8. Corrigir nomes de variáveis
    for nome_errado, nome_correto in diagnostico["correcoes_variaveis"]:
        codigo_corrigido = re.sub(
            r"\b" + re.escape(nome_errado) + r"\b",
            nome_correto,
            codigo_corrigido
        )

    # 9. Corrigir dois-pontos no if
    novas_linhas = []
    for linha in codigo_corrigido.splitlines():
        if re.match(r"^if\b.*[^:]$", linha.strip()):
            linha += ":"
        novas_linhas.append(linha)
    codigo_corrigido = "\n".join(novas_linhas)

    # 10. Corrigir indentação simples do if
    linhas = codigo_corrigido.splitlines()
    novas_linhas = []
    for i, linha in enumerate(linhas):
        texto = linha.strip()
        if texto.startswith("if ") and texto.endswith(":"):
            novas_linhas.append(linha)
            if i + 1 < len(linhas):
                proxima = linhas[i + 1]
                if proxima.strip() and not proxima.startswith((" ", "\t")):
                    novas_linhas.append("    " + proxima)
                else:
                    novas_linhas.append(proxima)
                for restante in linhas[i + 2:]:
                    novas_linhas.append(restante)
                break
        else:
            novas_linhas.append(linha)

    return "\n".join(novas_linhas)
