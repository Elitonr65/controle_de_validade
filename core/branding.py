import json
import os
import shutil

from core.config import APP_NOME, BASE, ICON_PATH as ICONO_PADRAO, LOGO_PATH as LOGO_PADRAO


_ARQ_BRANDING = os.path.join(BASE, "branding.json")
_DIR_BRANDING = os.path.join(BASE, "branding")


def _garantir_pasta():
    os.makedirs(_DIR_BRANDING, exist_ok=True)
    return _DIR_BRANDING


def _txt(valor):
    if valor is None:
        return ""
    return str(valor).strip()


def _ler_raw():
    if not os.path.exists(_ARQ_BRANDING):
        return {}
    try:
        with open(_ARQ_BRANDING, encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _salvar_raw(data):
    _garantir_pasta()
    with open(_ARQ_BRANDING, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def _copiar_logo(origem):
    src = _txt(origem)
    if not src or not os.path.exists(src):
        return ""

    _garantir_pasta()
    ext = os.path.splitext(src)[1].lower() or ".png"
    if ext not in (".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp"):
        ext = ".png"
    dst = os.path.join(_DIR_BRANDING, f"logo_cliente{ext}")
    try:
        shutil.copy2(src, dst)
        return dst
    except Exception:
        return ""


def get_branding():
    raw = _ler_raw()
    empresa = _txt(raw.get("company_name"))
    logo_custom = _txt(raw.get("logo_path"))
    logo = logo_custom

    if not logo or not os.path.exists(logo):
        logo = LOGO_PADRAO

    empresa_exib = empresa or APP_NOME
    titulo = APP_NOME if not empresa else f"{APP_NOME} - {empresa}"
    rodape = "Notile Systems" if not empresa else f"{empresa} | Powered by {APP_NOME}"

    return {
        "app_name": APP_NOME,
        "company_name": empresa_exib,
        "custom_company_name": empresa,
        "custom_logo_path": logo_custom,
        "logo_path": logo,
        "icon_path": ICONO_PADRAO,
        "title": titulo,
        "footer": rodape,
        "is_custom": bool(empresa or raw.get("logo_path")),
    }


def get_app_name():
    return get_branding()["app_name"]


def get_company_name():
    return get_branding()["company_name"]


def get_logo_path():
    return get_branding()["logo_path"]


def get_icon_path():
    # Icone da aplicacao permanece fixo/original.
    return ICONO_PADRAO


def get_window_title():
    return get_branding()["title"]


def get_footer_text():
    return get_branding()["footer"]


def salvar_personalizacao(nome_empresa=None, logo_origem=None, icone_origem=None):
    data = _ler_raw()

    if nome_empresa is not None:
        data["company_name"] = _txt(nome_empresa)

    if logo_origem is not None:
        logo_txt = _txt(logo_origem)
        if not logo_txt:
            data["logo_path"] = ""
        else:
            logo_dst = _copiar_logo(logo_txt)
            if not logo_dst:
                return False, "Não foi possível salvar a logo selecionada."
            data["logo_path"] = logo_dst

    # Mantido por compatibilidade de assinatura: personalizacao de icone removida.
    _ = icone_origem
    data.pop("icon_path", None)
    _salvar_raw(data)
    return True, "Personalização salva com sucesso."


def restaurar_padrao():
    _salvar_raw({"company_name": "", "logo_path": ""})
    return True, "Tema padrão restaurado."
