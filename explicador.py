def gerar_explicacao(diagnostico):
    linhas = ["===== EXPLICAÇÃO DA IA MAX ====="]
    encontrou_erro = False

    if diagnostico["erros_print"]:
        encontrou_erro = True
        linhas.append("\nERRO: comando print escrito incorretamente.")
        linhas.append("SOLUÇÃO: utilize print() para mostrar informações.")

    if diagnostico["erro_parentese"]:
        encontrou_erro = True
        linhas.append("\nERRO: parêntese não foi fechado.")
        linhas.append("SOLUÇÃO: adicione o parêntese ) que está faltando.")

    for errado, correto in diagnostico["correcoes_variaveis"]:
        encontrou_erro = True
        linhas.append(f"\nERRO: variável {errado} não foi encontrada.")
        linhas.append(f"SOLUÇÃO: utilize a variável {correto}")

    for dicionario, errado, correto in diagnostico["correcoes_chaves"]:
        encontrou_erro = True
        linhas.append(f"\nERRO: chave {errado} não encontrada no dicionário {dicionario}")
        linhas.append(f"SOLUÇÃO: utilize a chave {correto}")

    for objeto, errado, correto in diagnostico["correcoes_atributos"]:
        encontrou_erro = True
        linhas.append(f"\nERRO: atributo {errado} não encontrado no objeto {objeto}")
        linhas.append(f"SOLUÇÃO: utilize o atributo {correto}")

    for objeto, errado, correto in diagnostico["correcoes_metodos"]:
        encontrou_erro = True
        linhas.append(f"\nERRO: método {errado} não encontrado no objeto {objeto}")
        linhas.append(f"SOLUÇÃO: utilize o método {correto}")

    for objeto, metodo, errado, correto in diagnostico["correcoes_argumentos_metodos"]:
        encontrou_erro = True
        linhas.append(f"\nERRO: argumento {errado} não pertence ao método {metodo}")
        linhas.append(f"OBJETO: {objeto}")
        linhas.append(f"SOLUÇÃO: utilize o argumento {correto}")

    for funcao, errado, correto in diagnostico["correcoes_argumentos_funcoes"]:
        encontrou_erro = True
        linhas.append(f"\nERRO: argumento {errado} não pertence à função {funcao}")
        linhas.append(f"SOLUÇÃO: utilize o argumento {correto}")

    for linha_chamada, funcao, total_obrig, total_enviados, faltando in diagnostico["argumentos_faltando"]:
        encontrou_erro = True
        lista_faltando = ", ".join(faltando)
        linhas.append("\nERRO DE ARGUMENTOS!")
        linhas.append(f"Linha: {linha_chamada}")
        linhas.append(f"PROBLEMA: a chamada {funcao}() exige {total_obrig} argumento(s) obrigatório(s), mas recebeu {total_enviados}.")
        linhas.append(f"FALTANDO: {lista_faltando}")
        linhas.append(f"SOLUÇÃO: informe o(s) argumento(s) {lista_faltando} ao chamar {funcao}().")

    for linha_chamada, funcao, max_aceitos, total_enviados in diagnostico["argumentos_excesso"]:
        encontrou_erro = True
        linhas.append("\nERRO DE EXCESSO DE ARGUMENTOS!")
        linhas.append(f"Linha: {linha_chamada}")
        linhas.append(f"PROBLEMA: a chamada {funcao}() aceita no máximo {max_aceitos} argumento(s) por posição, mas recebeu {total_enviados}.")
        linhas.append(f"MOTIVO: a função {funcao}() foi definida com apenas {max_aceitos} parâmetro(s) posicional(is) e não sabe o que fazer com os valores extras.")
        linhas.append(f"SOLUÇÃO: remova os {total_enviados - max_aceitos} argumento(s) extra(s) ao chamar {funcao}().")

    for linha_tipo, operador, tipo_esq, tipo_dir in diagnostico["erros_tipos"]:
        encontrou_erro = True
        linhas.append("\nERRO DE TIPOS INCOMPATÍVEIS!")
        linhas.append(f"Linha: {linha_tipo}")
        linhas.append(f"PROBLEMA: tentativa de usar o operador '{operador}' entre '{tipo_esq}' e '{tipo_dir}'.")
        linhas.append("MOTIVO: o Python não permite misturar texto (str) com números (int/float) em operações matemáticas.")
        if operador == "+":
            linhas.append("SOLUÇÃO: use int() ou float() para somar números (ex.: int(idade) + 5) ou str() para juntar textos.")
        else:
            linhas.append("SOLUÇÃO: converta o texto para número usando int() ou float() antes de calcular.")

    if diagnostico["erro_dois_pontos"]:
        encontrou_erro = True
        linhas.append("\nERRO DE SINTAXE!")
        linhas.append(f"Linha: {diagnostico['linha_dois_pontos']}")
        linhas.append("PROBLEMA: faltaram dois-pontos depois do if.")
        linhas.append("MOTIVO: o Python exige : no final do comando if.")
        linhas.append("SOLUÇÃO: adicione : ao final da condição.")

    if diagnostico["erro_indentacao"]:
        encontrou_erro = True
        linhas.append("\nERRO DE INDENTAÇÃO!")
        linhas.append(f"Linha: {diagnostico['linha_indentacao']}")
        linhas.append("PROBLEMA: o comando está sem o recuo necessário.")
        linhas.append("MOTIVO: o Python utiliza espaços para organizar blocos.")
        linhas.append("SOLUÇÃO: adicione 4 espaços antes do comando.")

    if diagnostico["erro_divisao_zero"]:
        encontrou_erro = True
        linhas.append("\nERRO MATEMÁTICO!")
        linhas.append(f"Linha: {diagnostico['linha_divisao']}")
        linhas.append("PROBLEMA: divisão por zero.")
        linhas.append("MOTIVO: não é possível dividir um número por zero.")
        linhas.append("SOLUÇÃO: utilize um divisor diferente de zero.")

    if not encontrou_erro:
        linhas.append("\nNenhum erro conhecido encontrado.")

    return "\n".join(linhas)


def explicar_erros(diagnostico):
    texto = gerar_explicacao(diagnostico)
    print("\n" + texto)
    return texto
