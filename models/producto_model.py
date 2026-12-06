from db import get_db_connection


class ProductoModel:

    @staticmethod
    def listar_activos():
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            sql = """
                SELECT id, nombre, descripcion, precio, stock, imagen
                FROM productos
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
            sql = "SELECT * FROM productos ORDER BY id ASC"
            cursor.execute(sql)
            return cursor.fetchall()
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def crear(nombre, descripcion, precio, stock, imagen="default_producto.jpg"):
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            sql = """
                INSERT INTO productos (nombre, descripcion, precio, stock, imagen, activo)
                VALUES (%s, %s, %s, %s, %s, TRUE)
            """
            cursor.execute(sql, (nombre.strip(), descripcion.strip(), precio, stock, imagen))
            conn.commit()
            return cursor.lastrowid
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def actualizar_stock(producto_id, nuevo_stock):
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            sql = "UPDATE productos SET stock = %s WHERE id = %s"
            cursor.execute(sql, (nuevo_stock, producto_id))
            conn.commit()
            return cursor.rowcount > 0
        finally:
            cursor.close()
            conn.close()