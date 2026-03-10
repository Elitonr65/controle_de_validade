import threading

from core import session
from core.produtos import listar_produtos


INTERVALO = 120
rodando = False
_ultima_msg = ""
_alerta_em_exibicao = False
_lock = threading.Lock()
_thread = None
_stop_event = None
_monitor_token = 0


def verificar():
    faixas = {
        "vencidos": [],
        "7": [],
        "15": [],
        "30": [],
    }

    for p in listar_produtos():
        faixa = p.get("faixa")

        if faixa == "vencido":
            faixas["vencidos"].append(p["nome"])
        elif faixa == "7":
            faixas["7"].append(p["nome"])
        elif faixa == "15":
            faixas["15"].append(p["nome"])
        elif faixa == "30":
            faixas["30"].append(p["nome"])

    return faixas


def _montar_mensagem(faixas):
    venc = faixas["vencidos"]
    a7 = faixas["7"]
    a15 = faixas["15"]
    a30 = faixas["30"]

    if not (venc or a7 or a15 or a30):
        return ""

    msg = []

    if venc:
        msg.append("VENCIDOS:")
        msg.extend(venc[:5])
        msg.append("")
    if a7:
        msg.append("ATE 7 DIAS:")
        msg.extend(a7[:5])
        msg.append("")
    if a15:
        msg.append("ATE 15 DIAS:")
        msg.extend(a15[:5])
        msg.append("")
    if a30:
        msg.append("ATE 30 DIAS:")
        msg.extend(a30[:5])

    return "\n".join(msg).strip()


def _mostrar_alerta(msg, token):
    # Popups desativados. A leitura de alertas agora ocorre pelo dashboard.
    return


def _loop(token, stop_event):
    global _ultima_msg

    while not stop_event.is_set():
        try:
            with _lock:
                if token != _monitor_token:
                    break

            if not session.USUARIO_LOGADO:
                _ultima_msg = ""
            else:
                atual = _montar_mensagem(verificar())
                if atual:
                    if atual != _ultima_msg:
                        _mostrar_alerta(atual, token)
                        _ultima_msg = atual
                else:
                    _ultima_msg = ""
        except Exception as e:
            print("Erro alerta:", e)

        if stop_event.wait(INTERVALO):
            break


def iniciar_monitoramento():
    global rodando, _ultima_msg, _thread, _stop_event, _monitor_token

    if not session.USUARIO_LOGADO:
        return

    with _lock:
        if _thread and _thread.is_alive():
            rodando = True
            return

        _monitor_token += 1
        token = _monitor_token
        _ultima_msg = ""
        _stop_event = threading.Event()
        _thread = threading.Thread(
            target=_loop,
            args=(token, _stop_event),
            daemon=True,
        )
        _thread.start()
        rodando = True


def parar_monitoramento():
    global rodando, _ultima_msg, _alerta_em_exibicao, _thread, _stop_event, _monitor_token

    with _lock:
        rodando = False
        _ultima_msg = ""
        _alerta_em_exibicao = False
        _monitor_token += 1

        stop_event = _stop_event
        _stop_event = None
        _thread = None

    if stop_event:
        stop_event.set()
