# Notile Control

Sistema desktop para Windows focado em gestao de validade e estoque multi-loja, com operacao offline, auditoria e controle de perdas.

## Visao geral
O Notile Control centraliza o cadastro de produtos e lotes por loja, acompanha vencimentos por faixa (3/7/15/30 dias), permite baixas com solicitacao e aprovacao por nivel, gera relatorios e registra auditoria das acoes. A aplicacao e 100% desktop e funciona sem internet.

## Principais recursos
- Cadastro de produtos (dados fixos) e lotes por loja (entrada de estoque).
- Controle de validade com alertas por faixa (3/7/15/30 dias).
- Baixas com solicitacao, aprovacao por gerente/admin e conclusao pelo solicitante.
- Painel administrativo: lojas, colaboradores, penalidades, auditoria, monitor e marca.
- Relatorios em PDF e exportacao em Excel.
- Personalizacao de marca (nome da empresa e logo).
- Perfis e permissoes: user, gerente, admin.
- Modo leitor para codigo de barras.

## Tecnologias
- Python 3
- Tkinter (UI)
- ReportLab (PDF)
- OpenPyXL (Excel)
- Pillow (imagens)
- TkCalendar (datas)

## Estrutura do projeto
- `core/`: regras de negocio, persistencia, relatorios, permissoes.
- `ui/`: telas e componentes Tkinter.
- `assets/`: logo e icone do app.
- `dados/`: arquivos locais auxiliares (quando aplicavel).
- `tests/`: testes automatizados.
- `main.py`: entrada com console.
- `main.pyw`: entrada sem console.
- `NotileControl.spec`: build do executavel (PyInstaller).
- `installer.iss`: build do instalador (Inno Setup).

## Requisitos
- Windows 10/11
- Python 3.10+ (recomendado)

Dependencias Python:
```
pip install -r requirements.txt
```

## Como executar (dev)
```
python main.py
```

Opcional (sem console):
```
python main.pyw
```

## Dados e persistencia
Os dados sao gravados localmente em CSV na pasta base do usuario:
```
C:\Users\<usuario>\Documents\NotileControl
```
Backup simples: copie essa pasta.

## Perfis e permissoes
- `user`: operacao do dia a dia, solicita baixas.
- `gerente`: aprova baixas e gerencia equipe da loja.
- `admin`: visao geral multi-loja e configuracoes.

## Personalizacao de marca
A personalizacao de nome e logo pode ser feita no Painel Master > Marca, mantendo a identidade original do sistema.

## Build do executavel (EXE)
```
pyinstaller NotileControl.spec
```
Saida:
```
dist/NotileControl.exe
```

## Build do instalador (Inno Setup)
```
"C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer.iss
```
Saida:
```
dist/NotileControl_Setup.exe
```

## Troubleshooting
- Erro de importacao (PIL/tkcalendar): reinstale as dependencias com `pip install -r requirements.txt`.
- Se o app abrir sem dados: verifique a pasta `Documents\NotileControl`.
- Para limpar cache de build: apague `build/` e `dist/` e rode o build novamente.
