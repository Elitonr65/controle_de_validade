import tkinter as tk
from tkinter import ttk
import os

from core.config import (
    COR_BG,
    COR_BORDA,
    COR_BTN,
    COR_CARD,
    COR_INPUT_BG,
    COR_INPUT_FG,
    COR_TXT,
    FONTE_PADRAO,
    FONTE_TITULO,
)
from core.branding import get_icon_path

try:
    from PIL import Image, ImageTk
except Exception:
    Image = None
    ImageTk = None


def aplicar_estilo_ttk(root):
    style = ttk.Style(root)

    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    style.configure(
        "Treeview",
        background=COR_INPUT_BG,
        fieldbackground=COR_INPUT_BG,
        foreground=COR_TXT,
        relief="sunken",
        borderwidth=2,
        rowheight=22,
        font=FONTE_PADRAO,
    )

    style.configure(
        "Treeview.Heading",
        background=COR_CARD,
        foreground=COR_TXT,
        relief="raised",
        borderwidth=2,
        font=FONTE_TITULO,
    )

    style.map(
        "Treeview.Heading",
        background=[("active", COR_BTN)],
    )

    style.configure(
        "TNotebook",
        background=COR_BG,
        borderwidth=0,
    )

    style.configure(
        "TNotebook.Tab",
        background=COR_CARD,
        foreground=COR_TXT,
        relief="raised",
        borderwidth=2,
        padding=(10, 4),
        font=FONTE_PADRAO,
    )

    style.map(
        "TNotebook.Tab",
        background=[("selected", COR_BTN)],
    )


def painel(parent, **kwargs):
    params = {
        "bg": COR_CARD,
        "bd": 2,
        "relief": "raised",
    }
    params.update(kwargs)
    return tk.Frame(parent, **params)


def botao(parent, text, command, **kwargs):
    params = {
        "text": text,
        "command": command,
        "bg": COR_BTN,
        "fg": COR_TXT,
        "activebackground": COR_CARD,
        "activeforeground": COR_TXT,
        "relief": "raised",
        "bd": 2,
        "highlightthickness": 1,
        "highlightbackground": COR_BORDA,
        "font": FONTE_PADRAO,
        "padx": 6,
        "pady": 3,
    }
    params.update(kwargs)
    return tk.Button(parent, **params)


def entrada(parent, **kwargs):
    params = {
        "bg": COR_INPUT_BG,
        "fg": COR_INPUT_FG,
        "insertbackground": COR_INPUT_FG,
        "relief": "sunken",
        "bd": 2,
        "font": FONTE_PADRAO,
    }
    params.update(kwargs)
    return tk.Entry(parent, **params)


def centralizar_janela(win, largura=None, altura=None):
    try:
        win.update_idletasks()
    except Exception:
        pass

    if largura is None:
        try:
            largura = int(win.winfo_width()) or int(win.winfo_reqwidth())
        except Exception:
            largura = 800

    if altura is None:
        try:
            altura = int(win.winfo_height()) or int(win.winfo_reqheight())
        except Exception:
            altura = 600

    try:
        largura_tela = int(win.winfo_screenwidth())
        altura_tela = int(win.winfo_screenheight())
    except Exception:
        largura_tela, altura_tela = 1366, 768

    x = max(0, (largura_tela - int(largura)) // 2)
    y = max(0, (altura_tela - int(altura)) // 2)
    win.geometry(f"{int(largura)}x{int(altura)}+{x}+{y}")


def aplicar_icone_janela(win):
    try:
        icon_path = get_icon_path()
        if icon_path and os.path.exists(icon_path):
            win.iconbitmap(icon_path)
    except Exception:
        pass


def maximizar_janela(win):
    for acao in (
        lambda: win.state("zoomed"),
        lambda: win.wm_state("zoomed"),
        lambda: win.attributes("-zoomed", True),
    ):
        try:
            acao()
            return
        except Exception:
            pass

    try:
        largura = int(win.winfo_screenwidth())
        altura = int(win.winfo_screenheight())
        win.geometry(f"{largura}x{altura}+0+0")
    except Exception:
        pass


def _canvas_tamanho(canvas):
    try:
        w = int(canvas.winfo_width())
        h = int(canvas.winfo_height())
    except Exception:
        w, h = 0, 0

    if w <= 2:
        try:
            w = int(canvas.cget("width"))
        except Exception:
            w = 140
    if h <= 2:
        try:
            h = int(canvas.cget("height"))
        except Exception:
            h = 140

    return max(1, w), max(1, h)


def renderizar_preview_imagem(
    canvas,
    cache_ref,
    caminho,
    texto_vazio="Sem foto",
    texto_inexistente="Foto\nnão encontrada",
    texto_invalida="Imagem\ninválida",
    texto_indisponivel="Visualização\nindisponível",
    modo="cover",
):
    w, h = _canvas_tamanho(canvas)
    caminho_img = str(caminho or "").strip()

    def _texto(msg):
        canvas.delete("all")
        canvas.create_text(
            w // 2,
            h // 2,
            text=msg,
            fill=COR_TXT,
            font=FONTE_PADRAO,
            justify="center",
        )
        cache_ref["img"] = None

    if not caminho_img:
        _texto(texto_vazio)
        return "sem_imagem"

    if not os.path.exists(caminho_img):
        _texto(texto_inexistente)
        return "nao_encontrada"

    if Image and ImageTk:
        try:
            img = Image.open(caminho_img).convert("RGB")
            iw, ih = img.size
            if iw <= 0 or ih <= 0:
                _texto(texto_invalida)
                return "invalida"

            try:
                resample = Image.Resampling.LANCZOS
            except Exception:
                resample = Image.LANCZOS

            if str(modo).lower() == "contain":
                esc = min(w / float(iw), h / float(ih))
                nw = max(1, int(iw * esc))
                nh = max(1, int(ih * esc))
                img = img.resize((nw, nh), resample)
                base = Image.new("RGB", (w, h), (255, 255, 255))
                px = (w - nw) // 2
                py = (h - nh) // 2
                base.paste(img, (px, py))
                final = base
            else:
                # cover: preenche todo o canvas, cortando excesso central.
                esc = max(w / float(iw), h / float(ih))
                nw = max(1, int(iw * esc))
                nh = max(1, int(ih * esc))
                img = img.resize((nw, nh), resample)
                left = max(0, (nw - w) // 2)
                top = max(0, (nh - h) // 2)
                final = img.crop((left, top, left + w, top + h))

            tk_img = ImageTk.PhotoImage(final)
            canvas.delete("all")
            canvas.create_image(w // 2, h // 2, image=tk_img)
            cache_ref["img"] = tk_img
            return "carregada"
        except Exception:
            pass

    try:
        tk_img = tk.PhotoImage(file=caminho_img)
        iw = max(1, tk_img.width())
        ih = max(1, tk_img.height())

        esc = min(w / float(iw), h / float(ih))
        if esc >= 1:
            mult = max(1, int(esc))
            tk_img = tk_img.zoom(mult, mult)
            iw = max(1, tk_img.width())
            ih = max(1, tk_img.height())
        else:
            div = max(1, int(round(1 / esc)))
            tk_img = tk_img.subsample(div, div)

        canvas.delete("all")
        canvas.create_image(w // 2, h // 2, image=tk_img)
        cache_ref["img"] = tk_img
        return "carregada"
    except Exception:
        _texto(texto_indisponivel)
        return "indisponivel"
