from werkzeug.security import generate_password_hash, check_password_hash
from db import get_db_connection


class UsuarioModel:

    @staticmethod
    def crear(nombre, telefono, email, password, rol="cliente"):
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            password_hash = generate_password_hash(password)
            sql = """
                INSERT INTO usuarios (nombre, telefono, email, password_hash, rol)
                VALUES (%s, %s, %s, %s, %s)
            """
            cursor.execute(sql, (nombre.strip(), telefono.strip(), email.strip().lower(), password_hash, rol))
            conn.commit()
            return cursor.lastrowid
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def buscar_por_email(email):
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            sql = "SELECT * FROM usuarios WHERE email = %s LIMIT 1"
            cursor.execute(sql, (email.strip().lower(),))
            return cursor.fetchone()
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def buscar_por_id(usuario_id):
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            sql = "SELECT id, nombre, telefono, email, rol, creado_en FROM usuarios WHERE id = %s LIMIT 1"
            cursor.execute(sql, (usuario_id,))
            return cursor.fetchone()
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def verificar_password(password_hash, password_plano):
        return check_password_hash(password_hash, password_plano)