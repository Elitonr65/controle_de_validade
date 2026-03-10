import csv
from datetime import datetime

from core import session
from core.lojas import arquivo_funcionarios, listar_lojas
from core.auditoria import registrar_acao


def _txt(valor):
    if valor is None:
        return ""
    return str(valor).strip()


def _gerar_id():
    return f"F{datetime.now().strftime('%Y%m%d%H%M%S%f')[-10:]}"


def _normalizar(dados):
    return {
        "id": _txt(dados.get("id")),
        "nome": _txt(dados.get("nome")),
        "cargo": _txt(dados.get("cargo")),
        "telefone": _txt(dados.get("telefone")),
        "cpf": _txt(dados.get("cpf")),
        "admissao": _txt(dados.get("admissao")),
        "status": _txt(dados.get("status")) or "Ativo",
        "foto": _txt(dados.get("foto")),
        # Opcional: vínculo com acesso ao sistema (cadastro unificado).
        "usuario": _txt(dados.get("usuario") or dados.get("user")),
        "perfil": _txt(dados.get("perfil")),
    }


def _registrar_auditoria(acao, detalhes, loja_nome):
    try:
        registrar_acao("funcionarios", acao, detalhes, loja=loja_nome)
    except Exception:
        pass


def listar_funcionarios(loja=None):
    loja_nome = loja if loja is not None else session.LOJA_ATUAL
    path = arquivo_funcionarios(loja_nome)

    itens = []
    with open(path, encoding="utf-8") as f:
        for row in csv.reader(f):
            if len(row) < 7:
                continue
            itens.append(
                {
                    "id": row[0],
                    "nome": row[1],
                    "cargo": row[2],
                    "telefone": row[3],
                    "cpf": row[4],
                    "admissao": row[5],
                    "status": row[6],
                    "foto": row[7] if len(row) > 7 else "",
                    "usuario": row[8] if len(row) > 8 else "",
                    "perfil": row[9] if len(row) > 9 else "",
                    "loja": loja_nome,
                }
            )
    return itens


def listar_funcionarios_geral():
    itens = []
    for loja_nome in listar_lojas():
        itens.extend(listar_funcionarios(loja_nome))

    itens.sort(key=lambda x: (str(x.get("loja", "")), str(x.get("nome", ""))))
    return itens


def salvar_funcionario(dados, loja=None):
    loja_nome = loja if loja is not None else session.LOJA_ATUAL
    d = _normalizar(dados)

    if not d["nome"]:
        return False, "Nome obrigatório."

    if not d["cargo"]:
        return False, "Cargo obrigatório."

    if not d["foto"]:
        return False, "Foto obrigatória para cadastrar colaborador."

    if not d["admissao"]:
        d["admissao"] = datetime.now().strftime("%d/%m/%Y")

    existentes = listar_funcionarios(loja_nome)
    if d["cpf"] and any(f["cpf"] == d["cpf"] for f in existentes):
        return False, "Já existe funcionário com este CPF nesta loja."

    d["id"] = d["id"] or _gerar_id()

    with open(arquivo_funcionarios(loja_nome), "a", newline="", encoding="utf-8") as f:
        csv.writer(f).writerow(
            [
                d["id"],
                d["nome"],
                d["cargo"],
                d["telefone"],
                d["cpf"],
                d["admissao"],
                d["status"],
                d["foto"],
                d.get("usuario", ""),
                d.get("perfil", ""),
            ]
        )

    _registrar_auditoria(
        "salvar",
        f"id={d['id']} nome={d['nome']} cargo={d['cargo']}",
        loja_nome,
    )

    return True, d["id"]


def editar_funcionario(func_id, dados, loja=None):
    loja_nome = loja if loja is not None else session.LOJA_ATUAL
    d = _normalizar(dados)

    linhas = []
    achou = False

    for f in listar_funcionarios(loja_nome):
        if f["id"] == func_id:
            achou = True

            nome = d["nome"] or f["nome"]
            cargo = d["cargo"] or f["cargo"]
            telefone = d["telefone"] or f["telefone"]
            cpf = d["cpf"] or f["cpf"]
            admissao = d["admissao"] or f["admissao"]
            status = d["status"] or f["status"] or "Ativo"
            foto = d["foto"] or f.get("foto", "")
            usuario = d.get("usuario") or f.get("usuario", "")
            perfil = d.get("perfil") or f.get("perfil", "")

            if cpf and any(
                outro["cpf"] == cpf and outro["id"] != func_id
                for outro in listar_funcionarios(loja_nome)
            ):
                return False, "CPF já utilizado por outro funcionário nesta loja."

            if not foto:
                return False, "Foto obrigatória para manter o cadastro do colaborador."

            linhas.append([func_id, nome, cargo, telefone, cpf, admissao, status, foto, usuario, perfil])
        else:
            linhas.append(
                [
                    f["id"],
                    f["nome"],
                    f["cargo"],
                    f["telefone"],
                    f["cpf"],
                    f["admissao"],
                    f["status"],
                    f.get("foto", ""),
                    f.get("usuario", ""),
                    f.get("perfil", ""),
                ]
            )

    if not achou:
        return False, "Funcionário não encontrado."

    with open(arquivo_funcionarios(loja_nome), "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(linhas)

    _registrar_auditoria("editar", f"id={func_id}", loja_nome)

    return True, "OK"


def excluir_funcionario(func_id, loja=None):
    loja_nome = loja if loja is not None else session.LOJA_ATUAL
    linhas = []
    removidos = 0

    for f in listar_funcionarios(loja_nome):
        if f["id"] == func_id:
            removidos += 1
            continue
        linhas.append(
            [
                f["id"],
                f["nome"],
                f["cargo"],
                f["telefone"],
                f["cpf"],
                f["admissao"],
                f["status"],
                f.get("foto", ""),
                f.get("usuario", ""),
                f.get("perfil", ""),
            ]
        )

    with open(arquivo_funcionarios(loja_nome), "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(linhas)

    if removidos > 0:
        _registrar_auditoria("excluir", f"id={func_id}", loja_nome)

    return removidos > 0


def transferir_funcionario(func_id, loja_origem, loja_destino):
    origem = _txt(loja_origem)
    destino = _txt(loja_destino)

    if not origem or not destino:
        return False, "Loja de origem e destino são obrigatórias."

    if origem == destino:
        return False, "Origem e destino não podem ser iguais."

    lojas = set(listar_lojas())
    if origem not in lojas or destino not in lojas:
        return False, "Loja de origem ou destino inválida."

    origem_lista = listar_funcionarios(origem)
    destino_lista = listar_funcionarios(destino)

    alvo = None
    for f in origem_lista:
        if f["id"] == func_id:
            alvo = f
            break

    if not alvo:
        return False, "Funcionário não encontrado na loja de origem."

    if alvo["cpf"] and any(x["cpf"] == alvo["cpf"] for x in destino_lista):
        return False, "Já existe funcionário com este CPF na loja de destino."

    # Regrava origem sem o funcionario transferido
    linhas_origem = []
    for f in origem_lista:
        if f["id"] == func_id:
            continue
        linhas_origem.append(
            [
                f["id"],
                f["nome"],
                f["cargo"],
                f["telefone"],
                f["cpf"],
                f["admissao"],
                f["status"],
                f.get("foto", ""),
                f.get("usuario", ""),
                f.get("perfil", ""),
            ]
        )

    with open(arquivo_funcionarios(origem), "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(linhas_origem)

    # Acrescenta no destino mantendo o mesmo ID
    with open(arquivo_funcionarios(destino), "a", newline="", encoding="utf-8") as f:
        csv.writer(f).writerow(
            [
                alvo["id"],
                alvo["nome"],
                alvo["cargo"],
                alvo["telefone"],
                alvo["cpf"],
                alvo["admissao"],
                alvo["status"],
                alvo.get("foto", ""),
                alvo.get("usuario", ""),
                alvo.get("perfil", ""),
            ]
        )

    _registrar_auditoria(
        "transferir_saida",
        f"id={func_id} destino={destino}",
        origem,
    )
    _registrar_auditoria(
        "transferir_entrada",
        f"id={func_id} origem={origem}",
        destino,
    )

    return True, "OK"
