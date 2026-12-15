

# Importando Libreria mysql.connector para conectar Python con MySQL
import os

import mysql.connector
from dotenv import load_dotenv

load_dotenv()


def connectionBD():
    try:
        connection = mysql.connector.connect(
            host=os.environ.get("DB_HOST", "127.0.0.1"),
            port=int(os.environ.get("DB_PORT", "3306")),
            user=os.environ.get("DB_USER", "root"),
            password=os.environ.get("DB_PASSWORD", ""),
            database=os.environ.get("DB_NAME", "escuela"),
            charset='utf8mb4',
            collation='utf8mb4_unicode_ci',
            raise_on_warnings=True
        )
        if connection.is_connected():
            print("Conexión exitosa a la BD")
            return connection

    except mysql.connector.Error as error:
        print(f"No se pudo conectar: {error}")
        raise

    raise mysql.connector.Error("MySQL no devolvió una conexión activa.")
