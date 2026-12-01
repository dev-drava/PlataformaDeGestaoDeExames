

def corrigir(questoes, respostas):
    certas = 0
    for questao in questoes:
        escolha = respostas.get(questao["id"])
        if escolha is not None and escolha == questao["correta"]:
            certas += 1
    return certas, len(questoes)


def calcular_nota(certas, total, escala=20):
    if total == 0:
        return 0.0
    return round(certas / total * escala, 1)


def situacao(nota, minimo=9.5):
    return "Aprovado" if nota >= minimo else "Reprovado"
