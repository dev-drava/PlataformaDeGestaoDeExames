from connect_db import start_connection


def notas_por_aluno(aluno_id):
    mydb = start_connection()
    mycursor = mydb.cursor(dictionary=True)

    sql = """
        select
            submissoes_exames.id as submissao_id,
            alunos.id as aluno_id,
            alunos.numero_aluno,
            alunos.nome,
            alunos.turma,
            exames.id as exame_id,
            exames.titulo as exame_titulo,
            submissoes_exames.data_submissao,
            submissoes_exames.pontuacao_total,
            submissoes_exames.estado
        from submissoes_exames
        join alunos on submissoes_exames.aluno_id = alunos.id
        join exames on submissoes_exames.exame_id = exames.id
        where alunos.id = %s
        order by submissoes_exames.data_submissao desc
    """
    mycursor.execute(sql, (aluno_id,))
    resultado = mycursor.fetchall()

    mycursor.close()
    mydb.close()
    return resultado


def notas_por_exame(exame_id):
    mydb = start_connection()
    mycursor = mydb.cursor(dictionary=True)

    sql = """
        select
            submissoes_exames.id as submissao_id,
            exames.id as exame_id,
            exames.titulo as exame_titulo,
            alunos.id as aluno_id,
            alunos.numero_aluno,
            alunos.nome,
            alunos.turma,
            submissoes_exames.data_submissao,
            submissoes_exames.pontuacao_total,
            submissoes_exames.estado
        from submissoes_exames
        join alunos on submissoes_exames.aluno_id = alunos.id
        join exames on submissoes_exames.exame_id = exames.id
        where exames.id = %s
        order by submissoes_exames.pontuacao_total desc
    """
    mycursor.execute(sql, (exame_id,))
    resultado = mycursor.fetchall()

    mycursor.close()
    mydb.close()
    return resultado