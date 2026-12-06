from db import get_db_connection


class ServicioModel:

    @staticmethod
    def listar_activos():
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            sql = """
                SELECT id, nombre, descripcion, precio, duracion_minutos, imagen
                FROM servicios
                WHERE activo = TRUE
                ORDER BY id ASC
            """
            cursor.execute(sql)
            return cursor.fetchall()
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def listar_todos():
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            sql = "SELECT * FROM servicios ORDER BY id ASC"
            cursor.execute(sql)
            return cursor.fetchall()
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def obtener_por_id(servicio_id):
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            sql = "SELECT * FROM servicios WHERE id = %s LIMIT 1"
            cursor.execute(sql, (servicio_id,))
            return cursor.fetchone()
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def crear(nombre, descripcion, precio, duracion_minutos, imagen="default_servicio.jpg"):
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            sql = """
                INSERT INTO servicios (nombre, descripcion, precio, duracion_minutos, imagen, activo)
                VALUES (%s, %s, %s, %s, %s, TRUE)
            """
            cursor.execute(sql, (nombre.strip(), descripcion.strip(), precio, duracion_minutos, imagen))
            conn.commit()
            return cursor.lastrowid
        finally:
            cursor.close()
            conn.close()