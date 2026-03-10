import os
import shutil
import tempfile

import core.auth as auth
import core.config as cfg
import core.lojas as lojas
import core.saude as saude
import core.session as session
import core.setup as setup
import core.users as users


class AppSandbox:
    """Temporary app data sandbox for deterministic tests."""

    def __enter__(self):
        self.tempdir = tempfile.mkdtemp(prefix="notile_tests_")

        self._orig = {
            "cfg.BASE": cfg.BASE,
            "cfg.USUARIOS": cfg.USUARIOS,
            "lojas.BASE": lojas.BASE,
            "setup.USUARIOS": setup.USUARIOS,
            "users.USUARIOS": users.USUARIOS,
            "auth.USUARIOS": auth.USUARIOS,
            "saude.BASE": saude.BASE,
            "saude.USUARIOS": saude.USUARIOS,
            "session.USUARIO_LOGADO": session.USUARIO_LOGADO,
            "session.PERFIL_LOGADO": session.PERFIL_LOGADO,
            "session.LOJA_ATUAL": session.LOJA_ATUAL,
            "session.LOJA_VINCULADA": session.LOJA_VINCULADA,
        }

        cfg.BASE = self.tempdir
        cfg.USUARIOS = os.path.join(self.tempdir, "usuarios.txt")

        lojas.BASE = cfg.BASE
        setup.USUARIOS = cfg.USUARIOS
        users.USUARIOS = cfg.USUARIOS
        auth.USUARIOS = cfg.USUARIOS
        saude.BASE = cfg.BASE
        saude.USUARIOS = cfg.USUARIOS

        os.makedirs(cfg.BASE, exist_ok=True)
        session.USUARIO_LOGADO = None
        session.PERFIL_LOGADO = None
        session.LOJA_ATUAL = "Matriz"
        session.LOJA_VINCULADA = "Matriz"

        return self

    def __exit__(self, exc_type, exc, tb):
        cfg.BASE = self._orig["cfg.BASE"]
        cfg.USUARIOS = self._orig["cfg.USUARIOS"]
        lojas.BASE = self._orig["lojas.BASE"]
        setup.USUARIOS = self._orig["setup.USUARIOS"]
        users.USUARIOS = self._orig["users.USUARIOS"]
        auth.USUARIOS = self._orig["auth.USUARIOS"]
        saude.BASE = self._orig["saude.BASE"]
        saude.USUARIOS = self._orig["saude.USUARIOS"]

        session.USUARIO_LOGADO = self._orig["session.USUARIO_LOGADO"]
        session.PERFIL_LOGADO = self._orig["session.PERFIL_LOGADO"]
        session.LOJA_ATUAL = self._orig["session.LOJA_ATUAL"]
        session.LOJA_VINCULADA = self._orig["session.LOJA_VINCULADA"]

        shutil.rmtree(self.tempdir, ignore_errors=True)

    @property
    def usuarios_path(self):
        return cfg.USUARIOS
