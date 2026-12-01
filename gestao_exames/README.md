# Plataforma de Gestão de Exames (frontend)

## Como correr
    python -m venv venv
    venv\Scripts\activate        (Windows)   |   source venv/bin/activate (Linux/Mac)
    pip install -r requirements.txt
    python app.py

Abrir http://127.0.0.1:5000  (login: professor/professor; os alunos entram com o nome e o número de aluno criados pelo professor)

## Estrutura
- app.py: rotas Flask e dados de exemplo (trocar pelas consultas à BD)
- templates/base.html: menu (navbar) e layout comum
- templates/*.html: uma página por funcionalidade
- static/css/style.css: estilos extra

## Ficheiros novos
- correcao.py: correção automática e cálculo da nota (função corrigir e calcular_nota)
- test_fluxo.py: teste do fluxo completo (python test_fluxo.py)
