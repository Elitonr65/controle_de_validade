import os

from . import base
from core.perdas import resumo_perdas


def _dados_loja_padrao():
    return {"endereco": "", "cidade": "", "telefone": "", "cnpj": ""}


def _criar_estilos_pdf(getSampleStyleSheet, ParagraphStyle, TA_CENTER):
    estilos = getSampleStyleSheet()
    estilos.add(
        ParagraphStyle(
            name="CorpMarca",
            parent=estilos["Normal"],
            fontName="Helvetica-Bold",
            fontSize=9.5,
            leading=11,
            textColor="#1F2A44",
            alignment=TA_CENTER,
        )
    )
    estilos.add(
        ParagraphStyle(
            name="CorpTitulo",
            parent=estilos["Title"],
            fontName="Helvetica-Bold",
            fontSize=15,
            leading=18,
            alignment=TA_CENTER,
            spaceAfter=2,
            textColor="#1F2A44",
        )
    )
    estilos.add(
        ParagraphStyle(
            name="CorpInfo",
            parent=estilos["Normal"],
            fontName="Helvetica",
            fontSize=9,
            leading=11,
            textColor="#2D3440",
        )
    )
    estilos.add(
        ParagraphStyle(
            name="CorpInfoBold",
            parent=estilos["Normal"],
            fontName="Helvetica-Bold",
            fontSize=9,
            leading=11,
            textColor="#2D3440",
        )
    )
    estilos.add(
        ParagraphStyle(
            name="CorpSecao",
            parent=estilos["Heading3"],
            fontName="Helvetica-Bold",
            fontSize=11,
            leading=13,
            textColor="#FFFFFF",
        )
    )
    return estilos


def _adicionar_cabecalho_pdf(
    elementos,
    estilos,
    titulo,
    subtitulo,
    app_name,
    company_name,
    logo_path,
    Image,
    ImageReader,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    colors,
):
    logo = None
    if os.path.exists(logo_path):
        try:
            iw, ih = ImageReader(logo_path).getSize()
            iw = float(iw or 0)
            ih = float(ih or 0)
            if iw > 0 and ih > 0:
                max_w = 180.0
                max_h = 56.0
                esc = min(max_w / iw, max_h / ih)
                draw_w = max(24.0, iw * esc)
                draw_h = max(24.0, ih * esc)
                logo = Image(logo_path, width=draw_w, height=draw_h)
                logo.hAlign = "CENTER"
            else:
                logo = Image(logo_path, width=40, height=40)
        except Exception:
            logo = None

    faixa_marca = f"{app_name}  |  RELATORIO CORPORATIVO"
    empresa_txt = str(company_name or "").strip()
    if empresa_txt and empresa_txt.lower() != app_name.lower():
        faixa_marca = f"{empresa_txt}  |  Powered by {app_name}"

    bloco_texto = [
        Paragraph(faixa_marca, estilos["CorpMarca"]),
        Paragraph(titulo, estilos["CorpTitulo"]),
        Paragraph(subtitulo, estilos["CorpInfo"]),
    ]

    if logo:
        # Logos horizontais ficam melhores centralizadas acima do texto.
        aspect = float(getattr(logo, "drawWidth", 1.0)) / max(1.0, float(getattr(logo, "drawHeight", 1.0)))
        if aspect >= 1.35:
            header = Table([[logo], [bloco_texto]], colWidths=[540])
        else:
            header = Table([[logo, bloco_texto]], colWidths=[78, 462])
    else:
        header = Table([[bloco_texto]], colWidths=[540])

    header.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
            ]
        )
    )
    elementos.append(header)

    linha = Table([[""]], colWidths=[540], rowHeights=[2])
    linha.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#1F2A44"))]))
    elementos.append(Spacer(1, 4))
    elementos.append(linha)
    elementos.append(Spacer(1, 10))


def _adicionar_bloco_loja_pdf(
    elementos,
    estilos,
    loja_nome,
    dados_loja,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    colors,
):
    faixa = Table([[Paragraph(f"LOJA: {loja_nome}", estilos["CorpSecao"])]], colWidths=[540])
    faixa.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#2E3B55")),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elementos.append(faixa)
    elementos.append(Spacer(1, 4))
    elementos.append(Paragraph(f"Endereco: {dados_loja.get('endereco') or '-'}", estilos["CorpInfo"]))
    elementos.append(
        Paragraph(
            f"Cidade: {dados_loja.get('cidade') or '-'} | Telefone: {dados_loja.get('telefone') or '-'} | CNPJ: {dados_loja.get('cnpj') or '-'}",
            estilos["CorpInfo"],
        )
    )
    elementos.append(Spacer(1, 6))


def _tabela_corporativa(linhas, Table, TableStyle, colors, col_widths=None):
    tabela = Table(linhas, repeatRows=1, colWidths=col_widths)
    tabela.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F2A44")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 8),
                ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                ("FONTSIZE", (0, 1), (-1, -1), 7.5),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#A0A9BB")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ALIGN", (0, 0), (-1, 0), "CENTER"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F4F6F9")]),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    return tabela


def _adicionar_resumo_perdas_pdf(elementos, estilos, resumo, Table, TableStyle, colors, Paragraph, Spacer):
    caixa = Table(
        [[
            Paragraph("Resumo da loja", estilos["CorpInfoBold"]),
            Paragraph(
                (
                    f"Eventos: {resumo['eventos']}  |  Qtd total: {resumo['qtd_total']}  |  "
                    f"Perda: {resumo['perda']}  |  Vencido: {resumo['vencido']}  |  "
                    f"Avaria: {resumo['avaria']}  |  Valor total: R$ {float(resumo['valor_total']):.2f}"
                ),
                estilos["CorpInfo"],
            ),
        ]],
        colWidths=[110, 430],
    )
    caixa.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#EEF2F7")),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#A0A9BB")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elementos.append(caixa)
    elementos.append(Spacer(1, 6))


def _importar_reportlab():
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.enums import TA_CENTER
    from reportlab.lib.utils import ImageReader
    from reportlab.lib import colors
    from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    return {
        "A4": A4,
        "ParagraphStyle": ParagraphStyle,
        "getSampleStyleSheet": getSampleStyleSheet,
        "TA_CENTER": TA_CENTER,
        "ImageReader": ImageReader,
        "colors": colors,
        "Image": Image,
        "Paragraph": Paragraph,
        "SimpleDocTemplate": SimpleDocTemplate,
        "Spacer": Spacer,
        "Table": Table,
        "TableStyle": TableStyle,
    }


def verificar_dependencia_reportlab():
    from reportlab.lib.pagesizes import A4  # noqa: F401


def gerar_pdf_produtos(
    destino,
    produtos,
    meta_lojas,
    titulo,
    subtitulo,
    logo_path,
    app_name="Notile Control",
    company_name="Notile Control",
):
    rb = _importar_reportlab()
    doc = rb["SimpleDocTemplate"](
        destino,
        pagesize=rb["A4"],
        leftMargin=27,
        rightMargin=27,
        topMargin=22,
        bottomMargin=22,
        title=titulo,
    )
    estilos = _criar_estilos_pdf(rb["getSampleStyleSheet"], rb["ParagraphStyle"], rb["TA_CENTER"])
    elementos = []

    _adicionar_cabecalho_pdf(
        elementos,
        estilos,
        titulo,
        subtitulo,
        app_name,
        company_name,
        logo_path,
        rb["Image"],
        rb["ImageReader"],
        rb["Paragraph"],
        rb["Spacer"],
        rb["Table"],
        rb["TableStyle"],
        rb["colors"],
    )

    grupos = base.agrupar_por_loja(produtos)
    for idx, loja_nome in enumerate(grupos.keys()):
        dados = meta_lojas.get(loja_nome, _dados_loja_padrao())
        _adicionar_bloco_loja_pdf(
            elementos,
            estilos,
            loja_nome,
            dados,
            rb["Paragraph"],
            rb["Spacer"],
            rb["Table"],
            rb["TableStyle"],
            rb["colors"],
        )
        tabela = _tabela_corporativa(
            base.linhas_tabela(grupos[loja_nome]),
            rb["Table"],
            rb["TableStyle"],
            rb["colors"],
            # Código, Barras, Descrição, Lote, Qtd, Chegada, Validade, Status
            col_widths=[45, 70, 160, 60, 35, 55, 55, 60],
        )
        elementos.append(tabela)
        if idx < len(grupos) - 1:
            elementos.append(rb["Spacer"](1, 12))

    doc.build(elementos)


def gerar_pdf_funcionarios(
    destino,
    funcs,
    meta_lojas,
    titulo,
    subtitulo,
    logo_path,
    app_name="Notile Control",
    company_name="Notile Control",
):
    rb = _importar_reportlab()
    doc = rb["SimpleDocTemplate"](
        destino,
        pagesize=rb["A4"],
        leftMargin=27,
        rightMargin=27,
        topMargin=22,
        bottomMargin=22,
        title=titulo,
    )
    estilos = _criar_estilos_pdf(rb["getSampleStyleSheet"], rb["ParagraphStyle"], rb["TA_CENTER"])
    elementos = []

    _adicionar_cabecalho_pdf(
        elementos,
        estilos,
        titulo,
        subtitulo,
        app_name,
        company_name,
        logo_path,
        rb["Image"],
        rb["ImageReader"],
        rb["Paragraph"],
        rb["Spacer"],
        rb["Table"],
        rb["TableStyle"],
        rb["colors"],
    )

    grupos = base.agrupar_por_loja(funcs)
    for idx, loja_nome in enumerate(grupos.keys()):
        dados = meta_lojas.get(loja_nome, _dados_loja_padrao())
        _adicionar_bloco_loja_pdf(
            elementos,
            estilos,
            loja_nome,
            dados,
            rb["Paragraph"],
            rb["Spacer"],
            rb["Table"],
            rb["TableStyle"],
            rb["colors"],
        )
        tabela = _tabela_corporativa(
            base.linhas_tabela_funcionarios(grupos[loja_nome]),
            rb["Table"],
            rb["TableStyle"],
            rb["colors"],
            col_widths=[88, 86, 78, 74, 88, 56, 38, 32],
        )
        elementos.append(tabela)
        if idx < len(grupos) - 1:
            elementos.append(rb["Spacer"](1, 12))

    doc.build(elementos)


def gerar_pdf_perdas(
    destino,
    perdas,
    meta_lojas,
    titulo,
    subtitulo,
    logo_path,
    app_name="Notile Control",
    company_name="Notile Control",
):
    rb = _importar_reportlab()
    doc = rb["SimpleDocTemplate"](
        destino,
        pagesize=rb["A4"],
        leftMargin=27,
        rightMargin=27,
        topMargin=22,
        bottomMargin=22,
        title=titulo,
    )
    estilos = _criar_estilos_pdf(rb["getSampleStyleSheet"], rb["ParagraphStyle"], rb["TA_CENTER"])
    elementos = []

    _adicionar_cabecalho_pdf(
        elementos,
        estilos,
        titulo,
        subtitulo,
        app_name,
        company_name,
        logo_path,
        rb["Image"],
        rb["ImageReader"],
        rb["Paragraph"],
        rb["Spacer"],
        rb["Table"],
        rb["TableStyle"],
        rb["colors"],
    )

    grupos = base.agrupar_por_loja(perdas)
    for idx, loja_nome in enumerate(grupos.keys()):
        dados = meta_lojas.get(loja_nome, _dados_loja_padrao())
        itens_loja = grupos[loja_nome]
        resumo = resumo_perdas(itens_loja)

        _adicionar_bloco_loja_pdf(
            elementos,
            estilos,
            loja_nome,
            dados,
            rb["Paragraph"],
            rb["Spacer"],
            rb["Table"],
            rb["TableStyle"],
            rb["colors"],
        )
        _adicionar_resumo_perdas_pdf(
            elementos,
            estilos,
            resumo,
            rb["Table"],
            rb["TableStyle"],
            rb["colors"],
            rb["Paragraph"],
            rb["Spacer"],
        )

        tabela = _tabela_corporativa(
            base.linhas_tabela_perdas(itens_loja),
            rb["Table"],
            rb["TableStyle"],
            rb["colors"],
            col_widths=[56, 38, 70, 38, 24, 48, 48, 48, 92, 36, 42],
        )
        elementos.append(tabela)
        if idx < len(grupos) - 1:
            elementos.append(rb["Spacer"](1, 14))

    doc.build(elementos)
