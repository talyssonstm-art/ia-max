import ast
import builtins
import difflib
import re

def pegar_nomes(alvo):
    if isinstance(alvo, ast.Name):
        return [alvo.id]
    if isinstance(alvo, (ast.Tuple, ast.List)):
        nomes = []
        for el in alvo.elts:
            nomes.extend(pegar_nomes(el))
        return nomes
    return []

def extrair_assinatura(no_funcao, ignorar_self=False):
    todos_pos = [a.arg for a in (no_funcao.args.posonlyargs + no_funcao.args.args)]
    if ignorar_self and todos_pos and todos_pos == "self":
        todos_pos = todos_pos[1:]
    qtd_def = len(no_funcao.args.defaults)
    obrig_pos = todos_pos[:-qtd_def] if qtd_def > 0 else list(todos_pos)
    obrig_kw = [kw.arg for kw, d in zip(no_funcao.args.kwonlyargs, no_funcao.args.kw_defaults) if d is None]
    return {
        "todos_posicionais": todos_pos,
        "obrigatorios_pos": obrig_pos,
        "obrigatorios_kw": obrig_kw,
        "tem_vararg": no_funcao.args.vararg is not None,
    }

def extrair_estrutura(no, caminho=()):
    estrutura = {}
    if isinstance(no, ast.Dict):
        chaves = {k.value for k in no.keys if isinstance(k, ast.Constant) and isinstance(k.value, str)}
        if chaves:
            estrutura[caminho] = chaves
        for k, v in zip(no.keys, no.values):
            if isinstance(k, ast.Constant) and isinstance(k.value, str):
                for niv, conj in extrair_estrutura(v, caminho + (k.value,)).items():
                    estrutura.setdefault(niv, set()).update(conj)
    elif isinstance(no, (ast.List, ast.Tuple, ast.Set)):
        for el in no.elts:
            for niv, conj in extrair_estrutura(el, caminho).items():
                estrutura.setdefault(niv, set()).update(conj)
    return estrutura

def obter_caminho(no):
    if isinstance(no, ast.Name):
        return no.id, []
    if isinstance(no, ast.Subscript):
        res = obter_caminho(no.value)
        if res and isinstance(no.slice, ast.Constant) and isinstance(no.slice.value, str):
            return res, res[1] + [no.slice.value]
    return None

def analisar_codigo(codigo):
    diag = {
        "erros_print": re.findall(r"\b(rint|prit|prnt)(?=\s*\()", codigo),
        "erro_parentese": codigo.count("(") > codigo.count(")"),
        "erro_dois_pontos": False, "linha_dois_pontos": None,
        "erro_indentacao": False, "linha_indentacao": None,
        "correcoes_variaveis": [], "correcoes_chaves": [],
        "correcoes_atributos": [], "correcoes_metodos": [],
        "correcoes_argumentos_metodos": [], "correcoes_argumentos_funcoes": [],
        "argumentos_faltando": [], "argumentos_excesso": [],
        "erros_tipos": [], "erro_divisao_zero": False, "linha_divisao": None,
    }

    linhas = codigo.splitlines()
    for i, linha in enumerate(linhas):
        txt = linha.strip()
        if re.match(r"^if\b.*[^:]$", txt):
            diag["erro_dois_pontos"], diag["linha_dois_pontos"] = True, i + 1
        if txt.startswith("if ") and (txt.endswith(":") or re.match(r"^if\b.*[^:]$", txt)):
            if i + 1 < len(linhas) and linhas[i + 1].strip() and not linhas[i + 1].startswith((" ", "\t")):
                diag["erro_indentacao"], diag["linha_indentacao"] = True, i + 2

    temp = re.sub(r"\b(rint|prit|prnt)(?=\s*\()", "print", codigo)
    l_temp = [(l + ")" if l.count("(") > l.count(")") else l) for l in temp.splitlines()]
    l_temp = [(l + ":" if re.match(r"^if\b.*[^:]$", l.strip()) else l) for l in l_temp]
    l_ind, pular = [], False
    for i, l in enumerate(l_temp):
        if pular:
            pular = False
            continue
        l_ind.append(l)
        if l.strip().startswith("if ") and l.strip().endswith(":") and i + 1 < len(l_temp):
            if l_temp[i + 1].strip() and not l_temp[i + 1].startswith((" ", "\t")):
                l_ind.append("    " + l_temp[i + 1])
                pular = True

    try:
        arvore = ast.parse("\n".join(l_ind))
    except SyntaxError:
        return diag

    definidas, usadas, nomes_funcoes, variaveis_loop = set(), set(), set(), []
    chaves_dic, est_dic, atr_cls, met_cls = {}, {}, {}, {}
    par_met, ass_met, par_fun, ass_fun, obj_cls = {}, {}, {}, {}, {}

    for no in arvore.body:
        if isinstance(no, (ast.FunctionDef, ast.AsyncFunctionDef)):
            par_fun[no.name] = {a.arg for a in (no.args.posonlyargs + no.args.args + no.args.kwonlyargs)}
            ass_fun[no.name] = extrair_assinatura(no)

    for no in ast.walk(arvore):
        if isinstance(no, ast.Name):
            (definidas if isinstance(no.ctx, ast.Store) else usadas).add(no.id)
        elif isinstance(no, ast.arg):
            definidas.add(no.arg)
        elif isinstance(no, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            nomes_funcoes.add(no.name)
        elif isinstance(no, (ast.For, ast.AsyncFor)):
            fim = getattr(no, "end_lineno", no.lineno)
            for nl in pegar_nomes(no.target):
                variaveis_loop.append((nl, no.lineno, fim))
        elif isinstance(no, ast.Assign):
            alvos = [n for a in no.targets for n in pegar_nomes(a)]
            est = extrair_estrutura(no.value)
            if est:
                todas = {c for conj in est.values() for c in conj}
                for a in alvos:
                    est_dic[a] = {niv: set(conj) for niv, conj in est.items()}
                    chaves_dic[a] = todas
            if isinstance(no.value, ast.Call) and isinstance(no.value.func, ast.Name):
                for a in alvos:
                    obj_cls[a] = no.value.func.id
        elif isinstance(no, ast.AnnAssign) and isinstance(no.target, ast.Name) and no.value:
            est = extrair_estrutura(no.value)
            if est:
                est_dic[no.target.id] = est
                chaves_dic[no.target.id] = {c for conj in est.values() for c in conj}
        elif isinstance(no, ast.ClassDef):
            atrs, mets = set(), set()
            for el in no.body:
                if isinstance(el, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    mets.add(el.name)
                    ps = [a.arg for a in el.args.args]
                    if ps and ps == "self":
                        ps = ps[1:]
                    par_met[(no.name, el.name)] = set(ps)
                    ass_met[(no.name, el.name)] = extrair_assinatura(el, True)
            for el in ast.walk(no):
                if isinstance(el, ast.Attribute) and isinstance(el.value, ast.Name) and el.value.id == "self" and isinstance(el.ctx, ast.Store):
                    atrs.add(el.attr)
            atr_cls[no.name], met_cls[no.name] = atrs, mets

    for no in ast.walk(arvore):
        if isinstance(no, (ast.For, ast.AsyncFor)) and isinstance(no.iter, ast.Name):
            elista = est_dic.get(no.iter.id, {})
            if elista:
                for nl in pegar_nomes(no.target):
                    est_dic[nl] = {niv: set(conj) for niv, conj in elista.items()}
                    chaves_dic[nl] = set(chaves_dic.get(no.iter.id, set()))

    for no in ast.walk(arvore):
        if isinstance(no, ast.Attribute) and isinstance(no.value, ast.Name):
            cls = obj_cls.get(no.value.id)
            if cls and atr_cls.get(cls) and no.attr not in atr_cls[cls]:
                for p in difflib.get_close_matches(no.attr, sorted(atr_cls[cls]), n=1, cutoff=0.6):
                    diag["correcoes_atributos"].append((no.value.id, no.attr, p))
        elif isinstance(no, ast.Call):
            if isinstance(no.func, ast.Attribute) and isinstance(no.func.value, ast.Name):
                obj, met = no.func.value.id, no.func.attr
                cls = obj_cls.get(obj)
                if cls:
                    if met_cls.get(cls) and met not in met_cls[cls]:
                        for p in difflib.get_close_matches(met, sorted(met_cls[cls]), n=1, cutoff=0.6):
                            diag["correcoes_metodos"].append((obj, met, p))
                    vp = par_met.get((cls, met), set())
                    for kw in no.keywords:
                        if kw.arg and vp and kw.arg not in vp:
                            for p in difflib.get_close_matches(kw.arg, sorted(vp), n=1, cutoff=0.6):
                                diag["correcoes_argumentos_metodos"].append((obj, met, kw.arg, p))
            elif isinstance(no.func, ast.Name):
                fn = no.func.id
                vp = par_fun.get(fn, set())
                for kw in no.keywords:
                    if kw.arg and vp and kw.arg not in vp:
                        for p in difflib.get_close_matches(kw.arg, sorted(vp), n=1, cutoff=0.6):
                            diag["correcoes_argumentos_funcoes"].append((fn, kw.arg, p))

    m_fn = {(f, e): c for f, e, c in diag["correcoes_argumentos_funcoes"]}
    m_mt = {(o, m, e): c for o, m, e, c in diag["correcoes_argumentos_metodos"]}

    for no in ast.walk(arvore):
        if isinstance(no, ast.Call):
            ass, cham, eh_m, obj, met = None, None, False, None, None
            if isinstance(no.func, ast.Name):
                cham, ass = no.func.id, ass_fun.get(no.func.id)
            elif isinstance(no.func, ast.Attribute) and isinstance(no.func.value, ast.Name):
                obj, met = no.func.value.id, no.func.attr
                if obj in obj_cls:
                    cham, ass, eh_m = f"{obj}.{met}", ass_met.get((obj_cls[obj], met)), True
            if ass and cham and not any(isinstance(a, ast.Starred) for a in no.args) and not any(k.arg is None for k in no.keywords):
                pre = set(ass["todos_posicionais"][:len(no.args)])
                for kw in no.keywords:
                    if kw.arg:
                        pre.add(m_mt.get((obj, met, kw.arg), kw.arg) if eh_m else m_fn.get((cham, kw.arg), kw.arg))
                falt = [p for p in (ass["obrigatorios_pos"] + ass["obrigatorios_kw"]) if p not in pre]
                if falt:
                    diag["argumentos_faltando"].append((no.lineno, cham, len(ass["obrigatorios_pos"]) + len(ass["obrigatorios_kw"]), len(pre), tuple(falt)))
                if not ass["tem_vararg"] and len(no.args) > len(ass["todos_posicionais"]):
                    diag["argumentos_excesso"].append((no.lineno, cham, len(ass["todos_posicionais"]), len(no.args)))

    for no in ast.walk(arvore):
        if isinstance(no, ast.Subscript):
            res = obter_caminho(no)
            if res and res[1]:
                nd, cam = res
                cv = est_dic.get(nd, {}).get(tuple(cam[:-1]), set())
                if cv and cam[-1] not in cv:
                    for p in difflib.get_close_matches(cam[-1], sorted(cv), n=1, cutoff=0.6):
                        diag["correcoes_chaves"].append((nd, cam[-1], p))

    validos = definidas | nomes_funcoes | set(dir(builtins))
    for nome in sorted(usadas - validos):
        sug = None
        for lu in [n.lineno for n in ast.walk(arvore) if isinstance(n, ast.Name) and n.id == nome and isinstance(n.ctx, ast.Load)]:
            cands = [(difflib.SequenceMatcher(None, nome, nl).ratio(), nl) for nl, ini, fim in variaveis_loop if ini <= lu <= fim and difflib.SequenceMatcher(None, nome, nl).ratio() >= 0.55]
            if cands:
                _, sug = max(cands)
                break
        if not sug:
            for p in difflib.get_close_matches(nome, sorted(definidas), n=1, cutoff=0.6):
                sug = p
        if sug:
            diag["correcoes_variaveis"].append((nome, sug))

    vars_val = {}
    for no in ast.walk(arvore):
        if isinstance(no, ast.Assign):
            for alvo in no.targets:
                if isinstance(alvo, ast.Name):
                    try:
                        vars_val[alvo.id] = ast.literal_eval(no.value)
                    except (ValueError, TypeError):
                        pass
        elif isinstance(no, ast.BinOp):
            ve, vd = None, None
            try:
                ve = ast.literal_eval(no.left)
            except (ValueError, TypeError):
                if isinstance(no.left, ast.Name):
                    ve = vars_val.get(no.left.id)
            try:
                vd = ast.literal_eval(no.right)
            except (ValueError, TypeError):
                if isinstance(no.right, ast.Name):
                    vd = vars_val.get(no.right.id)
            if isinstance(no.op, ast.Div) and vd == 0:
                diag["erro_divisao_zero"], diag["linha_divisao"] = True, no.lineno
            if isinstance(no.op, (ast.Add, ast.Sub, ast.Div)) and ve is not None and vd is not None:
                if (isinstance(ve, str) and isinstance(vd, (int, float)) and not isinstance(vd, bool)) or (isinstance(vd, str) and isinstance(ve, (int, float)) and not isinstance(ve, bool)):
                    op = "+" if isinstance(no.op, ast.Add) else ("-" if isinstance(no.op, ast.Sub) else "/")
                    diag["erros_tipos"].append((no.lineno, op, type(ve).__name__, type(vd).__name__))

    for k in ["correcoes_variaveis", "correcoes_chaves", "correcoes_atributos", "correcoes_metodos", "correcoes_argumentos_metodos", "correcoes_argumentos_funcoes", "argumentos_faltando", "argumentos_excesso", "erros_tipos"]:
        diag[k] = list(dict.fromkeys(diag[k]))

    return diag
