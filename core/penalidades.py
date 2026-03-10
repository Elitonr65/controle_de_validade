import csv
import os
import re
import unicodedata
from datetime import datetime
from xml.sax.saxutils import escape

from core import session
from core.appdata import get_loja_padrao
from core.auditoria import registrar_acao
from core.branding import get_company_name, get_logo_path
from core.lojas import arquivo_penalidades, listar_lojas


TIPOS_PENALIDADE = ("advertencia", "suspensao")


def _txt(valor):
    if valor is None:
        return ""
    return str(valor).strip()


def _esc(valor):
    return escape(_txt(valor))


def _esc_com_quebra(valor):
    txt = _txt(valor)
    if not txt:
        return ""
    return "<br/>".join(escape(parte) for parte in txt.splitlines())


def _normalizar_motivo_texto(valor):
    txt = " ".join(_txt(valor).split())
    if not txt:
        return "motivo não informado"

    txt = txt[0].upper() + txt[1:] if len(txt) > 1 else txt.upper()
    if txt.endswith("."):
        txt = txt[:-1]
    return txt


def _nome_gerente_documento(valor):
    nome = _txt(valor)
    if not nome:
        return "Gerente Responsavel"

    if nome.lower() in ("admin", "administrador"):
        return "Gerente Responsavel"

    return nome


def _slug_arquivo(valor, fallback="arquivo"):
    txt = _txt(valor)
    if not txt:
        return fallback

    txt = unicodedata.normalize("NFKD", txt)
    txt = txt.encode("ascii", "ignore").decode("ascii")
    txt = txt.lower()
    txt = re.sub(r"[^a-z0-9]+", "_", txt).strip("_")

    if not txt:
        return fallback
    return txt[:50]


def _nome_arquivo_penalidade(penalidade):
    nome_colab = _slug_arquivo(penalidade.get("funcionario_nome"), fallback="colaborador")
    tipo = _normalizar_tipo(penalidade.get("tipo"))
    tipo_txt = "suspensao" if tipo == "suspensao" else "advertencia"
    data = datetime.now().strftime("%Y%m%d")
    return f"penalidade_{nome_colab}_{tipo_txt}_{data}.pdf"


def _parse_data(valor):
    txt = _txt(valor)
    if not txt:
        return None
    try:
        return datetime.strptime(txt, "%d/%m/%Y").date()
    except ValueError:
        return None


def _parse_data_hora(valor):
    txt = _txt(valor)
    if not txt:
        return datetime.min

    for fmt in ("%d/%m/%Y %H:%M:%S", "%d/%m/%Y %H:%M"):
        try:
            return datetime.strptime(txt, fmt)
        except ValueError:
            pass

    return datetime.min


def _normalizar_tipo(valor):
    txt = _txt(valor).lower()
    if txt in ("adv", "advertencia", "advertencia escrita"):
        return "advertencia"
    if txt in ("suspensao", "suspensao disciplinar"):
        return "suspensao"
    return txt


def _gerar_id():
    return f"P{datetime.now().strftime('%Y%m%d%H%M%S%f')[-10:]}"


def calcular_dias_suspensao(data_inicio, data_fim):
    dt_inicio = _parse_data(data_inicio)
    dt_fim = _parse_data(data_fim)
    if not dt_inicio or not dt_fim:
        return 0

    dias = (dt_fim - dt_inicio).days + 1
    if dias <= 0:
        return 0
    return dias


def _registrar_auditoria(acao, detalhes, loja_nome):
    try:
        registrar_acao("penalidades", acao, detalhes, loja=loja_nome)
    except Exception:
        pass


def _normalizar(dados):
    return {
        "id": _txt(dados.get("id")),
        "data_registro": _txt(dados.get("data_registro")),
        "funcionario_id": _txt(dados.get("funcionario_id")),
        "funcionario_nome": _txt(dados.get("funcionario_nome")),
        "funcionario_cargo": _txt(dados.get("funcionario_cargo")),
        "funcionario_cpf": _txt(dados.get("funcionario_cpf")),
        "funcionario_telefone": _txt(dados.get("funcionario_telefone")),
        "loja": _txt(dados.get("loja")),
        "tipo": _normalizar_tipo(dados.get("tipo")),
        "motivo": _txt(dados.get("motivo")),
        "inicio_suspensao": _txt(dados.get("inicio_suspensao")),
        "fim_suspensao": _txt(dados.get("fim_suspensao")),
        "dias_suspensao": _txt(dados.get("dias_suspensao")),
        "gerente_responsavel": _txt(dados.get("gerente_responsavel")),
        "testemunha_1": _txt(dados.get("testemunha_1")),
        "testemunha_2": _txt(dados.get("testemunha_2")),
    }


def _ler_arquivo_loja(loja_nome):
    itens = []

    with open(arquivo_penalidades(loja_nome), encoding="utf-8") as f:
        for row in csv.reader(f):
            if len(row) < 16:
                row = row + [""] * (16 - len(row))

            if not _txt(row[0]):
                continue

            itens.append(
                {
                    "id": row[0],
                    "data_registro": row[1],
                    "funcionario_id": row[2],
                    "funcionario_nome": row[3],
                    "funcionario_cargo": row[4],
                    "funcionario_cpf": row[5],
                    "funcionario_telefone": row[6],
                    "loja": row[7] or loja_nome,
                    "tipo": _normalizar_tipo(row[8]),
                    "motivo": row[9],
                    "inicio_suspensao": row[10],
                    "fim_suspensao": row[11],
                    "dias_suspensao": row[12],
                    "gerente_responsavel": row[13],
                    "testemunha_1": row[14],
                    "testemunha_2": row[15],
                }
            )

    return itens


def listar_penalidades(loja=None):
    loja_nome = _txt(loja if loja is not None else session.LOJA_ATUAL) or get_loja_padrao()

    itens = []
    if loja_nome == "GERAL":
        for nome in listar_lojas():
            itens.extend(_ler_arquivo_loja(nome))
    else:
        itens.extend(_ler_arquivo_loja(loja_nome))

    itens.sort(
        key=lambda x: (
            _parse_data_hora(x.get("data_registro")),
            _txt(x.get("id")),
        ),
        reverse=True,
    )
    return itens


def obter_penalidade(penalidade_id, loja=None):
    alvo = _txt(penalidade_id)
    if not alvo:
        return None

    for item in listar_penalidades(loja=loja):
        if _txt(item.get("id")) == alvo:
            return item

    return None


def salvar_penalidade(dados, loja=None):
    d = _normalizar(dados)
    loja_nome = _txt(loja if loja is not None else d.get("loja") or session.LOJA_ATUAL) or get_loja_padrao()
    d["loja"] = loja_nome

    if not d["funcionario_id"] or not d["funcionario_nome"]:
        return False, "Selecione um funcionário válido."

    if d["tipo"] not in TIPOS_PENALIDADE:
        return False, "Tipo de penalidade inválido. Use advertência ou suspensão."

    if not d["motivo"]:
        return False, "Motivo obrigatório."

    if not d["data_registro"]:
        d["data_registro"] = datetime.now().strftime("%d/%m/%Y %H:%M")

    if d["tipo"] == "suspensao":
        dt_inicio = _parse_data(d["inicio_suspensao"])
        dt_fim = _parse_data(d["fim_suspensao"])
        if not dt_inicio or not dt_fim:
            return False, "Suspensão exige data inicial e final válidas."

        dias = calcular_dias_suspensao(d["inicio_suspensao"], d["fim_suspensao"])
        if dias <= 0:
            return False, "Período de suspensão inválido."
        d["dias_suspensao"] = str(dias)
    else:
        d["inicio_suspensao"] = ""
        d["fim_suspensao"] = ""
        d["dias_suspensao"] = "0"

    d["id"] = d["id"] or _gerar_id()

    with open(arquivo_penalidades(loja_nome), "a", newline="", encoding="utf-8") as f:
        csv.writer(f).writerow(
            [
                d["id"],
                d["data_registro"],
                d["funcionario_id"],
                d["funcionario_nome"],
                d["funcionario_cargo"],
                d["funcionario_cpf"],
                d["funcionario_telefone"],
                d["loja"],
                d["tipo"],
                d["motivo"],
                d["inicio_suspensao"],
                d["fim_suspensao"],
                d["dias_suspensao"],
                d["gerente_responsavel"],
                d["testemunha_1"],
                d["testemunha_2"],
            ]
        )

    _registrar_auditoria(
        "salvar",
        (
            f"id={d['id']} funcionario={d['funcionario_id']} "
            f"tipo={d['tipo']} dias={d['dias_suspensao']}"
        ),
        loja_nome,
    )
    return True, d["id"]


def _texto_formal_penalidade(penalidade):
    tipo = _normalizar_tipo(penalidade.get("tipo"))

    empresa = _txt(penalidade.get("empresa")) or get_company_name()
    loja = _txt(penalidade.get("loja")) or get_loja_padrao()
    funcionario_nome = _txt(penalidade.get("funcionario_nome")) or "N/A"
    funcionario_cpf = _txt(penalidade.get("funcionario_cpf")) or "N/A"
    funcionario_cargo = _txt(penalidade.get("funcionario_cargo")) or "N/A"
    motivo = _normalizar_motivo_texto(penalidade.get("motivo"))
    data_reg = _txt(penalidade.get("data_registro")) or datetime.now().strftime("%d/%m/%Y %H:%M")
    data_fato = _txt(penalidade.get("data_fato")) or data_reg[:10]

    if tipo == "suspensao":
        inicio = _txt(penalidade.get("inicio_suspensao")) or "-"
        fim = _txt(penalidade.get("fim_suspensao")) or "-"
        dias = _txt(penalidade.get("dias_suspensao"))
        if not dias:
            dias_calc = calcular_dias_suspensao(inicio, fim)
            dias = str(dias_calc) if dias_calc > 0 else "0"

        return [
            (
                "Por meio deste instrumento, a empresa "
                f"{empresa}, unidade {loja}, aplica SUSPENS\u00c3O DISCIPLINAR ao(a) "
                f"colaborador(a) {funcionario_nome}, CPF {funcionario_cpf}, cargo "
                f"{funcionario_cargo}, em raz\u00e3o de {motivo}."
            ),
            (
                "A suspens\u00e3o ser\u00e1 cumprida pelo per\u00edodo de "
                f"{dias} dia(s), com in\u00edcio em {inicio} e t\u00e9rmino em {fim}, sem "
                "presta\u00e7\u00e3o de servi\u00e7os durante o per\u00edodo, conforme normas internas "
                "e legisla\u00e7\u00e3o aplic\u00e1vel."
            ),
            (
                "O(a) colaborador(a) declara ci\u00eancia desta medida, ficando ciente de que "
                "a reincid\u00eancia em condutas da mesma natureza poder\u00e1 resultar em novas "
                "san\u00e7\u00f5es disciplinares, inclusive medidas mais gravosas, nos termos da "
                "legisla\u00e7\u00e3o e das normas internas."
            ),
        ]

    return [
        (
            "Por meio deste instrumento, a empresa "
            f"{empresa}, unidade {loja}, aplica ADVERT\u00caNCIA DISCIPLINAR ao(a) "
            f"colaborador(a) {funcionario_nome}, CPF {funcionario_cpf}, cargo "
            f"{funcionario_cargo}, em raz\u00e3o de {motivo}, fato ocorrido em {data_fato}."
        ),
        (
            "Fica o(a) colaborador(a) formalmente orientado(a) a cumprir integralmente "
            "as normas internas, os procedimentos operacionais e as diretrizes de conduta "
            "da empresa, a partir desta data."
        ),
        (
            "O presente registro possui car\u00e1ter educativo e disciplinar, e a "
            "reincid\u00eancia poder\u00e1 ensejar medidas mais severas, inclusive suspens\u00e3o "
            "disciplinar e demais provid\u00eancias cab\u00edveis, conforme legisla\u00e7\u00e3o vigente."
        ),
    ]


def gerar_pdf_penalidade(penalidade, destino=None):
    if not penalidade:
        return False, "Selecione um registro de penalidade para imprimir."

    try:
        from reportlab.lib.enums import TA_JUSTIFY
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.colors import black, lightgrey
        from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
        from reportlab.platypus import (
            Image,
            Paragraph,
            SimpleDocTemplate,
            Spacer,
            Table,
            TableStyle,
        )
    except ModuleNotFoundError:
        return False, "Biblioteca 'reportlab' não encontrada. Instale para imprimir."

    if not destino:
        try:
            from tkinter import filedialog
        except Exception:
            return False, "Não foi possível abrir o seletor de arquivo para impressão."

        destino = filedialog.asksaveasfilename(
            initialfile=_nome_arquivo_penalidade(penalidade),
            defaultextension=".pdf",
        )
        if not destino:
            return False, "cancelado"

    doc = SimpleDocTemplate(destino, pagesize=A4)
    estilos = getSampleStyleSheet()
    estilo_texto = ParagraphStyle(
        "FormalTexto",
        parent=estilos["Normal"],
        alignment=TA_JUSTIFY,
        leading=12,
        fontSize=9,
    )
    estilo_secao = ParagraphStyle(
        "FormalSecao",
        parent=estilos["Heading4"],
        spaceAfter=4,
        fontSize=10,
    )
    elementos = []

    logo_path = get_logo_path()
    if os.path.exists(logo_path):
        elementos.append(Image(logo_path, 56, 56))
        elementos.append(Spacer(1, 4))

    tipo = _normalizar_tipo(penalidade.get("tipo"))
    titulo = "Documento de Advert\u00eancia Disciplinar"
    if tipo == "suspensao":
        titulo = "Documento de Suspens\u00e3o Disciplinar"

    data_reg = _txt(penalidade.get("data_registro")) or datetime.now().strftime("%d/%m/%Y %H:%M")
    loja = _txt(penalidade.get("loja")) or get_loja_padrao()
    motivo = _esc_com_quebra(penalidade.get("motivo")) or "-"

    elementos.append(Paragraph(titulo, estilos["Title"]))
    elementos.append(Paragraph(f"Data: {data_reg}", estilos["Normal"]))
    elementos.append(Paragraph(f"Loja: {loja}", estilos["Normal"]))
    elementos.append(Spacer(1, 6))

    elementos.append(Paragraph(f"<b>Motivo:</b> {motivo}", estilos["Normal"]))
    elementos.append(Spacer(1, 4))

    if tipo == "suspensao":
        ini = _esc(penalidade.get("inicio_suspensao")) or "-"
        fim = _esc(penalidade.get("fim_suspensao")) or "-"
        dias = _esc(penalidade.get("dias_suspensao")) or "0"
        elementos.append(
            Paragraph(
                f"<b>Tipo:</b> Suspens\u00e3o | <b>In\u00edcio:</b> {ini} | <b>Fim:</b> {fim} | <b>Dias:</b> {dias}",
                estilos["Normal"],
            )
        )
    else:
        elementos.append(Paragraph("<b>Tipo:</b> Advert\u00eancia escrita", estilos["Normal"]))

    elementos.append(Spacer(1, 4))
    elementos.append(Paragraph("Termo de Ci\u00eancia e Fundamenta\u00e7\u00e3o", estilo_secao))

    for paragrafo in _texto_formal_penalidade(penalidade):
        elementos.append(Paragraph(_esc(paragrafo), estilo_texto))
        elementos.append(Spacer(1, 3))

    elementos.append(Spacer(1, 6))
    elementos.append(
        Paragraph(
            "Declaro estar ciente do conte\u00fado deste documento e das medidas aplicadas.",
            estilo_texto,
        )
    )
    elementos.append(Spacer(1, 6))

    colaborador = _txt(penalidade.get("funcionario_nome")) or " "
    gerente = _nome_gerente_documento(penalidade.get("gerente_responsavel"))
    testemunha_1 = _txt(penalidade.get("testemunha_1")) or " "
    testemunha_2 = _txt(penalidade.get("testemunha_2")) or " "

    assinaturas = Table(
        [
            ["Assinatura do Colaborador", "Assinatura do Gerente"],
            ["______________________________", "______________________________"],
            [f"Nome: {colaborador}", f"Nome: {gerente}"],
            ["Data: ____/____/______", "Data: ____/____/______"],
            ["Assinatura da Testemunha 1", "Assinatura da Testemunha 2"],
            ["______________________________", "______________________________"],
            [f"Nome: {testemunha_1}", f"Nome: {testemunha_2}"],
            ["Data: ____/____/______", "Data: ____/____/______"],
        ],
        colWidths=[260, 260],
    )
    assinaturas.setStyle(
        TableStyle(
            [
                ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                ("TOPPADDING", (0, 0), (-1, -1), 2),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTNAME", (0, 4), (-1, 4), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
            ]
        )
    )
    elementos.append(assinaturas)

    doc.build(elementos)
    return True, destino
