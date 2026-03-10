# Arquitetura do Projeto

## Objetivo
Separar responsabilidades sem quebrar compatibilidade com telas e testes existentes.

## Estrutura Atual

### `core/`
- Fachadas e módulos de domínio legados.
- `core/relatorios.py` atua como orquestrador (permissões, fluxo, mensagens).

### `core/services/reporting/`
- `base.py`: contexto, títulos, agrupamento e linhas de tabela.
- `pdf.py`: geração de PDFs e layout corporativo.
- `excel.py`: exportação para Excel.

### Compatibilidade
- `core/relatorios_base.py`, `core/relatorios_pdf.py`, `core/relatorios_excel.py`
  continuam existindo como ponte para os novos módulos.

## Próxima Evolução Recomendada
1. Criar `core/services/people/` para colaboradores e penalidades.
2. Criar `core/services/inventory/` para produtos, perdas e plano de ação.
3. Criar `ui/views/` para separar telas por contexto (dashboard, admin, relatórios).
