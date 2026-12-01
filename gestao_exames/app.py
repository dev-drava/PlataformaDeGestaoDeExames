import json
from datetime import date
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash

from correcao import corrigir, calcular_nota
from exames import (
    criar_questao,
    listar_questoes,
    criar_exame,
    listar_exames,
    buscar_exame,
    adicionar_questao_ao_exame,
    listar_questoes_do_exame,
)
from alunos_submissoes import (
    criar_aluno,
    listar_alunos,
    criar_submissao,
    atualizar_submissao,
    registar_resposta,
)
from relatorios import (
    notas_por_aluno,
    notas_por_exame,
)

app = Flask(__name__)
app.secret_key = "MPLA"

UTILIZADORES = {
    "professor": {"senha": "professor", "perfil": "professor"},
}


def login_obrigatorio(funcao):
    @wraps(funcao)
    def verificar(*args, **kwargs):
        if "utilizador" not in session:
            return redirect(url_for("login"))
        return funcao(*args, **kwargs)
    return verificar


def so_professor(funcao):
    @wraps(funcao)
    def verificar(*args, **kwargs):
        if session.get("perfil") != "professor":
            flash("Só o professor pode aceder a esta página.", "danger")
            return redirect(url_for("exames"))
        return funcao(*args, **kwargs)
    return verificar


def so_aluno(funcao):
    @wraps(funcao)
    def verificar(*args, **kwargs):
        if session.get("perfil") != "aluno":
            flash("Só os alunos podem fazer provas.", "danger")
            return redirect(url_for("exames"))
        return funcao(*args, **kwargs)
    return verificar


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        nome = request.form.get("utilizador") or request.form.get("username") or ""
        senha = request.form.get("senha") or request.form.get("password") or ""
        dados = UTILIZADORES.get(nome)
        if dados and dados["senha"] == senha:
            session["utilizador"] = nome
            session["perfil"] = dados["perfil"]
            return redirect(url_for("inicio"))

        for aluno in listar_alunos():
            if aluno["nome"].strip().lower() == nome.strip().lower() and str(aluno["numero_aluno"]) == senha.strip():
                session["utilizador"] = aluno["nome"]
                session["perfil"] = "aluno"
                session["aluno_id"] = aluno["id"]
                return redirect(url_for("exames"))
        flash("Utilizador ou palavra-passe incorretos.", "danger")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/")
@login_obrigatorio
def inicio():
    if session.get("perfil") == "aluno":
        return redirect(url_for("exames"))
    exames_db = listar_exames()
    questoes_db = listar_questoes()
    alunos_db = listar_alunos()
    turmas_db = list({a.get("turma") for a in alunos_db if a.get("turma")})

    totais = {
        "exames": len(exames_db),
        "questoes": len(questoes_db),
        "turmas": len(turmas_db),
        "alunos": len(alunos_db),
    }
    return render_template("inicio.html", totais=totais, exames=exames_db[:5])


@app.route("/exames")
@login_obrigatorio
def exames():
    return render_template("exames.html", exames=listar_exames())


@app.route("/exames/novo", methods=["GET", "POST"])
@login_obrigatorio
@so_professor
def exame_novo():
    alunos_db = listar_alunos()
    turmas_db = [{"nome": t, "ano": "2026/2027", "alunos": sum(1 for a in alunos_db if a.get("turma") == t)}
                 for t in sorted({a.get("turma") for a in alunos_db if a.get("turma")})]
    questoes_db = [
        {"id": q["id"], "enunciado": q["texto"], "disciplina": q["disciplina"]}
        for q in listar_questoes()
    ]

    if request.method == "POST":
        titulo = request.form.get("titulo") or ""
        disciplina = request.form.get("disciplina") or "geral"
        data_inicio = request.form.get("data") or date.today()
        duracao = request.form.get("duracao") or 45
        criado_por = session.get("utilizador")

        ids = [int(q_id) for q_id in request.form.getlist("questoes")]
        enunciados = request.form.getlist("nova_enunciado")
        opcoes = [request.form.getlist(f"nova_opcao{n}") for n in range(1, 5)]
        corretas = request.form.getlist("nova_correta")

        novas = []
        for i, enunciado in enumerate(enunciados):
            if enunciado.strip():
                novas.append((enunciado.strip(), [lista[i] for lista in opcoes], int(corretas[i])))

        if not ids and not novas:
            flash("Adicione pelo menos uma questão ao exame.", "warning")
            return render_template("exame_form.html", turmas=turmas_db, questoes=questoes_db)

        for enunciado, ops, correta in novas:
            ids.append(criar_questao(
                enunciado,
                "múltipla-escolha",
                json.dumps(ops, ensure_ascii=False),
                correta,
                "media",
                disciplina,
            ))

        exame_id = criar_exame(titulo, data_inicio, duracao, criado_por)
        for ordem, q_id in enumerate(ids, start=1):
            adicionar_questao_ao_exame(exame_id, q_id, 10.0, ordem)

        flash("Exame criado com sucesso!", "success")
        return redirect(url_for("exames"))

    return render_template("exame_form.html", turmas=turmas_db, questoes=questoes_db)


@app.route("/questoes", methods=["GET", "POST"])
@login_obrigatorio
@so_professor
def questoes():
    if request.method == "POST":
        enunciado = request.form.get("enunciado") or ""
        disciplina = request.form.get("disciplina") or "geral"
        opcoes = [request.form.get(f"opcao{n}") or "" for n in range(1, 5)]
        correta = int(request.form.get("correta") or 0)

        criar_questao(
            enunciado,
            "múltipla-escolha",
            json.dumps(opcoes, ensure_ascii=False),
            correta,
            "media",
            disciplina,
        )
        flash("Questão adicionada ao banco de questões.", "success")
        return redirect(url_for("questoes"))

    questoes_formatadas = []
    for q in listar_questoes():
        try:
            ops = json.loads(q.get("opcoes_json") or "[]")
        except Exception:
            ops = []
        questoes_formatadas.append({
            "id": q["id"],
            "enunciado": q["texto"],
            "opcoes": ops,
            "correta": int(q.get("resposta_correta") or 0),
            "disciplina": q["disciplina"],
        })

    return render_template("questoes.html", questoes=questoes_formatadas)


@app.route("/turmas")
@login_obrigatorio
@so_professor
def turmas():
    alunos_db = listar_alunos()
    lista_turmas = [
        {
            "nome": nome,
            "ano": "2026/2027",
            "alunos": sum(1 for a in alunos_db if a.get("turma") == nome),
        }
        for nome in sorted({a.get("turma") for a in alunos_db if a.get("turma")})
    ]
    return render_template("turmas.html", turmas=lista_turmas)


@app.route("/alunos", methods=["GET", "POST"])
@login_obrigatorio
@so_professor
def alunos():
    if request.method == "POST":
        numero = request.form.get("numero") or request.form.get("numero_aluno")
        nome = request.form.get("nome") or ""
        email = request.form.get("email") or f"aluno{numero}@escola.com"
        turma = request.form.get("turma") or ""
        criar_aluno(numero, nome, email, turma)
        flash("Aluno registado com sucesso!", "success")
        return redirect(url_for("alunos"))

    alunos_db = listar_alunos()
    alunos_formatados = [
        {"id": a["id"], "numero": a["numero_aluno"], "nome": a["nome"], "turma": a["turma"]}
        for a in alunos_db
    ]
    turmas_db = [{"nome": t} for t in sorted({a.get("turma") for a in alunos_db if a.get("turma")})]
    return render_template("alunos.html", alunos=alunos_formatados, turmas=turmas_db)


@app.route("/resultados")
@login_obrigatorio
def resultados():
    if session.get("perfil") == "aluno":
        lista = [
            {"aluno": r["nome"], "exame": r["exame_titulo"], "nota": float(r["pontuacao_total"])}
            for r in notas_por_aluno(session["aluno_id"])
        ]
        return render_template("resultados.html", resultados=lista, alunos=[], exames=[],
                               filtro_aluno="", filtro_exame="")

    filtro_aluno = request.args.get("aluno", "")
    filtro_exame = request.args.get("exame", "")
    alunos_db = listar_alunos()
    exames_db = listar_exames()
    lista = []

    if filtro_aluno:
        aluno_escolhido = next((a for a in alunos_db if a["nome"] == filtro_aluno), None)
        if aluno_escolhido:
            for r in notas_por_aluno(aluno_escolhido["id"]):
                lista.append({
                    "aluno": r["nome"],
                    "exame": r["exame_titulo"],
                    "nota": float(r["pontuacao_total"]),
                })
    elif filtro_exame:
        exame_escolhido = next((e for e in exames_db if e["titulo"] == filtro_exame), None)
        if exame_escolhido:
            for r in notas_por_exame(exame_escolhido["id"]):
                lista.append({
                    "aluno": r["nome"],
                    "exame": r["exame_titulo"],
                    "nota": float(r["pontuacao_total"]),
                })
    else:
        for e in exames_db:
            for r in notas_por_exame(e["id"]):
                lista.append({
                    "aluno": r["nome"],
                    "exame": r["exame_titulo"],
                    "nota": float(r["pontuacao_total"]),
                })

    return render_template(
        "resultados.html",
        resultados=lista,
        alunos=alunos_db,
        exames=exames_db,
        filtro_aluno=filtro_aluno,
        filtro_exame=filtro_exame,
    )


def media(notas):
    return round(sum(notas) / len(notas), 1) if notas else 0.0


@app.route("/relatorios")
@login_obrigatorio
def relatorios():
    if session.get("perfil") == "aluno":
        notas_aluno = notas_por_aluno(session["aluno_id"])
        notas = [float(r["pontuacao_total"]) for r in notas_aluno]
        por_aluno = [{"nome": session["utilizador"], "provas": len(notas), "media": media(notas)}]
        por_exame = []
        for titulo in sorted({r["exame_titulo"] for r in notas_aluno}):
            notas_exame = [float(r["pontuacao_total"]) for r in notas_aluno if r["exame_titulo"] == titulo]
            por_exame.append({"nome": titulo, "provas": len(notas_exame), "media": media(notas_exame)})
        return render_template("relatorios.html", por_aluno=por_aluno, por_exame=por_exame)

    alunos_db = listar_alunos()
    exames_db = listar_exames()

    por_aluno = []
    for a in alunos_db:
        notas = [float(r["pontuacao_total"]) for r in notas_por_aluno(a["id"])]
        por_aluno.append({"nome": a["nome"], "provas": len(notas), "media": media(notas)})

    por_exame = []
    for e in exames_db:
        notas = [float(r["pontuacao_total"]) for r in notas_por_exame(e["id"])]
        por_exame.append({"nome": e["titulo"], "provas": len(notas), "media": media(notas)})

    return render_template("relatorios.html", por_aluno=por_aluno, por_exame=por_exame)


@app.route("/prova/<int:exame_id>", methods=["GET", "POST"])
@login_obrigatorio
@so_aluno
def prova(exame_id):
    exame = buscar_exame(exame_id)
    if exame is None:
        flash("Exame não encontrado.", "warning")
        return redirect(url_for("exames"))

    questoes_db = listar_questoes_do_exame(exame_id)
    if not questoes_db:
        flash("Este exame ainda não tem questões associadas.", "warning")
        return redirect(url_for("exames"))

    questoes_prova = []
    for q in questoes_db:
        try:
            ops = json.loads(q.get("opcoes_json") or "[]")
        except Exception:
            ops = []
        questoes_prova.append({
            "id": q["questao_id"],
            "enunciado": q["texto"],
            "opcoes": ops,
            "correta": int(q.get("resposta_correta") or 0),
            "pontuacao": float(q.get("pontuacao") or 0),
        })

    if request.method == "POST":
        respostas = {}
        for q in questoes_prova:
            escolha = request.form.get(f"q{q['id']}")
            respostas[q["id"]] = int(escolha) if escolha is not None else None

        certas, total = corrigir(questoes_prova, respostas)
        nota = calcular_nota(certas, total)

        aluno_id = session["aluno_id"]
        submissao_id = criar_submissao(exame_id, aluno_id, date.today(), 0, "em_andamento")
        for q in questoes_prova:
            escolha = respostas.get(q["id"])
            certa = escolha is not None and escolha == q["correta"]
            pontos = q["pontuacao"] if certa else 0
            registar_resposta(submissao_id, q["id"], str(escolha if escolha is not None else ""), pontos)
        atualizar_submissao(submissao_id, nota, "corrigido")

        return render_template(
            "prova_resultado.html",
            exame=exame,
            certas=certas,
            total=total,
            nota=nota,
        )

    return render_template("prova.html", exame=exame, questoes=questoes_prova)


@app.route("/utilizadores")
@login_obrigatorio
@so_professor
def utilizadores():
    lista = [{"nome": nome, "perfil": dados["perfil"]} for nome, dados in UTILIZADORES.items()]
    return render_template("utilizadores.html", utilizadores=lista)


if __name__ == "__main__":
    from werkzeug.serving import make_server
    print("A correr em http://127.0.0.1:5000")
    srv = make_server("127.0.0.1", 5000, app)
    srv.serve_forever()