
import os
import mysql.connector
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))


def get_connection():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT", 3306)),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME")
    )


def execute_query(query, params=None):
    conexao = get_connection()
    cursor = conexao.cursor(dictionary=True)

    try:
        cursor.execute(query, params or ())

        if cursor.with_rows:
            return cursor.fetchall()

        conexao.commit()
        return cursor.rowcount

    finally:
        cursor.close()
        conexao.close()


def execute_one(query, params=None):
    conexao = get_connection()
    cursor = conexao.cursor(dictionary=True)

    try:
        cursor.execute(query, params or ())
        return cursor.fetchone()

    finally:
        cursor.close()
        conexao.close()


def execute_insert(query, params=None):
    conexao = get_connection()
    cursor = conexao.cursor()

    try:
        cursor.execute(query, params or ())
        conexao.commit()
        return cursor.lastrowid

    finally:
        cursor.close()
        conexao.close()
