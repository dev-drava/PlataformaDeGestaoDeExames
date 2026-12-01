from connect_db import start_connection


def criar_utilizador(nome, email, senha, role="operador"):
    mydb = start_connection()
    mycursor = mydb.cursor()

    sql = """
        insert into utilizadores (nome, email, senha, role)
        values (%s, %s, %s, %s)
    """
    valores = (nome, email, senha, role)

    mycursor.execute(sql, valores)
    mydb.commit()
    novo_id = mycursor.lastrowid

    mycursor.close()
    mydb.close()
    return novo_id


def buscar_utilizador_por_email(email):
    mydb = start_connection()
    mycursor = mydb.cursor(dictionary=True)

    mycursor.execute("select * from utilizadores where email = %s", (email,))
    resultado = mycursor.fetchone()

    mycursor.close()
    mydb.close()
    return resultado


def buscar_utilizador(utilizador_id):
    mydb = start_connection()
    mycursor = mydb.cursor(dictionary=True)

    mycursor.execute("select * from utilizadores where id = %s", (utilizador_id,))
    resultado = mycursor.fetchone()

    mycursor.close()
    mydb.close()
    return resultado


def listar_utilizadores():
    mydb = start_connection()
    mycursor = mydb.cursor(dictionary=True)

    mycursor.execute("select id, nome, email, role from utilizadores")
    resultado = mycursor.fetchall()

    mycursor.close()
    mydb.close()
    return resultado