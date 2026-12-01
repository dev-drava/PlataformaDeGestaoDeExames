import app as modulo
from correcao import corrigir, calcular_nota

QUESTOES, EXAMES, EXAME_QUESTOES, ALUNOS, SUBMISSOES = [], [], [], [], []


def criar_questao(texto, tipo, opcoes_json, resposta_correta, dificuldade, disciplina):
    QUESTOES.append({"id": len(QUESTOES) + 1, "texto": texto, "opcoes_json": opcoes_json,
                     "resposta_correta": resposta_correta, "disciplina": disciplina})
    return len(QUESTOES)


def criar_exame(titulo, data_hora_inicio, duracao_minutos, criado_por):
    EXAMES.append({"id": len(EXAMES) + 1, "titulo": titulo, "data_hora_inicio": data_hora_inicio,
                   "duracao_minutos": duracao_minutos, "criado_por": criado_por})
    return len(EXAMES)


def adicionar_questao_ao_exame(exame_id, questao_id, pontuacao, ordem):
    EXAME_QUESTOES.append({"exame_id": exame_id, "questao_id": questao_id, "pontuacao": pontuacao})


def listar_questoes_do_exame(exame_id):
    lista = []
    for eq in EXAME_QUESTOES:
        if eq["exame_id"] == exame_id:
            q = QUESTOES[eq["questao_id"] - 1]
            lista.append({"questao_id": q["id"], "texto": q["texto"], "opcoes_json": q["opcoes_json"],
                          "resposta_correta": q["resposta_correta"], "pontuacao": eq["pontuacao"]})
    return lista


def criar_aluno(numero, nome, email, turma):
    ALUNOS.append({"id": len(ALUNOS) + 1, "numero_aluno": numero, "nome": nome, "turma": turma})
    return len(ALUNOS)


def criar_submissao(exame_id, aluno_id, data, pontuacao_total=0, estado="em_andamento"):
    SUBMISSOES.append({"id": len(SUBMISSOES) + 1, "exame_id": exame_id, "aluno_id": aluno_id,
                       "pontuacao_total": pontuacao_total})
    return len(SUBMISSOES)


def atualizar_submissao(submissao_id, pontuacao_total, estado):
    SUBMISSOES[submissao_id - 1]["pontuacao_total"] = pontuacao_total


def notas(campo, valor):
    lista = []
    for s in SUBMISSOES:
        if s[campo] == valor:
            lista.append({"nome": ALUNOS[s["aluno_id"] - 1]["nome"],
                          "exame_titulo": EXAMES[s["exame_id"] - 1]["titulo"],
                          "pontuacao_total": s["pontuacao_total"]})
    return lista


modulo.criar_questao = criar_questao
modulo.listar_questoes = lambda: QUESTOES
modulo.criar_exame = criar_exame
modulo.listar_exames = lambda: EXAMES
modulo.buscar_exame = lambda exame_id: EXAMES[exame_id - 1] if exame_id <= len(EXAMES) else None
modulo.adicionar_questao_ao_exame = adicionar_questao_ao_exame
modulo.listar_questoes_do_exame = listar_questoes_do_exame
modulo.criar_aluno = criar_aluno
modulo.listar_alunos = lambda: ALUNOS
modulo.criar_submissao = criar_submissao
modulo.atualizar_submissao = atualizar_submissao
modulo.registar_resposta = lambda *args: None
modulo.notas_por_aluno = lambda aluno_id: notas("aluno_id", aluno_id)
modulo.notas_por_exame = lambda exame_id: notas("exame_id", exame_id)

app = modulo.app


def entrar(nome, senha=None):
    cliente = app.test_client()
    cliente.post("/login", data={"utilizador": nome, "senha": senha or nome})
    return cliente


def testar_correcao():
    questoes = [{"id": 1, "correta": 0}, {"id": 2, "correta": 2}]
    certas, total = corrigir(questoes, {1: 0, 2: 1})
    assert (certas, total) == (1, 2)
    assert calcular_nota(certas, total) == 10.0


def testar_fluxo():
    assert app.test_client().get("/").status_code == 302
    assert entrar("admin").get("/").status_code == 302
    assert entrar("operador").get("/").status_code == 302

    professor = entrar("professor")
    professor.post("/questoes", data={"enunciado": "2+2?", "disciplina": "Mat",
                                      "opcao1": "3", "opcao2": "4", "opcao3": "5",
                                      "opcao4": "6", "correta": "1"})
    professor.post("/alunos", data={"numero_aluno": "666", "nome": "Edson", "turma": "GPSI 12ºA"})
    professor.post("/alunos", data={"numero_aluno": "1", "nome": "Ana", "turma": "GPSI 12ºA"})
    professor.post("/exames/novo", data={"titulo": "Teste Final", "data": "2026-12-20",
                                         "duracao": "30", "questoes": ["1"]})
    assert len(QUESTOES) == 1 and len(ALUNOS) == 2 and len(EXAMES) == 1

    assert professor.get("/prova/1").status_code == 302
    professor.post("/prova/1", data={"q1": "1"})
    assert len(SUBMISSOES) == 0
    assert b"Fazer prova" not in professor.get("/exames").data

    assert entrar("Edson", "123").get("/exames").status_code == 302

    edson = entrar("Edson", "666")
    assert b"Fazer prova" in edson.get("/exames").data
    resposta = edson.post("/prova/1", data={"q1": "1"})
    assert resposta.status_code == 200 and b"20.0" in resposta.data
    assert SUBMISSOES[-1]["pontuacao_total"] == 20.0 and SUBMISSOES[-1]["aluno_id"] == 1

    ana = entrar("Ana", "1")
    ana.post("/prova/1", data={"q1": "0"})
    assert SUBMISSOES[-1]["pontuacao_total"] == 0.0 and SUBMISSOES[-1]["aluno_id"] == 2

    pagina = edson.get("/resultados").data
    assert b"Edson" in pagina and b"Ana" not in pagina and b"20.0" in pagina
    pagina = edson.get("/relatorios").data
    assert b"Edson" in pagina and b"Ana" not in pagina and b"Teste Final" in pagina
    assert b"Edson" not in ana.get("/resultados").data

    for rota in ["/", "/questoes", "/turmas", "/alunos", "/exames/novo", "/utilizadores"]:
        assert edson.get(rota).status_code == 302, rota
    edson.post("/questoes", data={"enunciado": "?", "correta": "0"})
    edson.post("/alunos", data={"numero_aluno": "2", "nome": "Batota", "turma": "X"})
    edson.post("/exames/novo", data={"titulo": "Batota", "duracao": "30"})
    assert len(QUESTOES) == 1 and len(ALUNOS) == 2 and len(EXAMES) == 1

    pagina = professor.get("/resultados").data
    assert b"Edson" in pagina and b"Ana" in pagina
    assert professor.get("/relatorios").status_code == 200
    assert professor.get("/utilizadores").status_code == 200

    professor.post("/exames/novo", data={
        "titulo": "Exame de Português", "disciplina": "Português", "data": "2026-12-21", "duracao": "20",
        "nova_enunciado": ["Plural de pão?", "Sinónimo de feliz?"],
        "nova_opcao1": ["pãos", "triste"], "nova_opcao2": ["pães", "contente"],
        "nova_opcao3": ["pãoes", "zangado"], "nova_opcao4": ["pão", "cansado"],
        "nova_correta": ["1", "1"],
    })
    assert len(EXAMES) == 2 and len(QUESTOES) == 3
    assert QUESTOES[-1]["disciplina"] == "Português"
    resposta = edson.post("/prova/2", data={"q2": "1", "q3": "0"})
    assert b"10.0" in resposta.data

    professor.post("/exames/novo", data={"titulo": "Vazio", "data": "2026-12-22", "duracao": "20"})
    assert len(EXAMES) == 2

    professor.get("/logout")
    assert professor.get("/utilizadores").status_code == 302


if __name__ == "__main__":
    testar_correcao()
    testar_fluxo()
    print("Todos os testes passaram.")
