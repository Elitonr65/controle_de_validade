import json
import os

import core.config as cfg


def _arq_appdata():
    # Nao cacheia BASE em nivel de modulo para permitir troca dinamica em testes.
    return os.path.join(cfg.BASE, "appdata.json")


def _ler():
    path = _arq_appdata()
    if not os.path.exists(path):
        return {}
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _salvar(data):
    try:
        path = _arq_appdata()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        # Configuracoes nao devem derrubar o app.
        pass


def _txt(valor):
    if valor is None:
        return ""
    return str(valor).strip()


def get_loja_padrao():
    data = _ler()
    loja = _txt(data.get("loja_padrao"))
    return loja or "Matriz"


def set_loja_padrao(nome_loja):
    loja = _txt(nome_loja).replace(" ", "_")
    if not loja:
        loja = "Matriz"
    data = _ler()
    data["loja_padrao"] = loja
    _salvar(data)
    return loja
