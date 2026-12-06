from datetime import datetime, timedelta
from db import get_db_connection
from models.servicio_model import ServicioModel


class CitaModel:

    @staticmethod
    def _a_minutos(hora_valor):
        if isinstance(hora_valor, timedelta):
            return int(hora_valor.total_seconds() // 60)
        if isinstance(hora_valor, datetime):
            return hora_valor.hour * 60 + hora_valor.minute
        # Soporta strings tipo "09:30" o "09:30:00"
        partes = str(hora_valor).split(":")
        return int(partes[0]) * 60 + int(partes[1])

    @staticmethod
    def hay_cruce_horario(fecha, hora_inicio_str, servicio_id):
        servicio = ServicioModel.obtener_por_id(servicio_id)
        if not servicio:
            return True

        nuevo_inicio = CitaModel._a_minutos(hora_inicio_str)
        nuevo_fin = nuevo_inicio + int(servicio["duracion_minutos"])

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            sql = """
                SELECT c.hora, s.duracion_minutos
                FROM citas c
                INNER JOIN servicios s ON c.servicio_id = s.id
                WHERE c.fecha = %s
                  AND c.estado IN ('pendiente', 'confirmada')
            """
            cursor.execute(sql, (fecha,))
            citas_dia = cursor.fetchall()

            for cita in citas_dia:
                existente_inicio = CitaModel._a_minutos(cita["hora"])
                existente_fin = existente_inicio + int(cita["duracion_minutos"])

                # Hay cruce si los intervalos [inicio, fin) se solapan
                if nuevo_inicio < existente_fin and nuevo_fin > existente_inicio:
                    return True

            return False
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def crear(usuario_id, servicio_id, fecha, hora, notas=""):
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            sql = """
                INSERT INTO citas (usuario_id, servicio_id, fecha, hora, estado, notas)
                VALUES (%s, %s, %s, %s, 'pendiente', %s)
            """
            cursor.execute(sql, (usuario_id, servicio_id, fecha, hora, notas.strip()))
            conn.commit()
            return cursor.lastrowid
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def listar_por_usuario(usuario_id):
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            sql = """
                SELECT c.id, c.fecha, c.hora, c.estado, c.notas,
                       s.nombre AS servicio_nombre, s.precio, s.duracion_minutos
                FROM citas c
                INNER JOIN servicios s ON c.servicio_id = s.id
                WHERE c.usuario_id = %s
                ORDER BY c.fecha DESC, c.hora DESC
            """
            cursor.execute(sql, (usuario_id,))
            return cursor.fetchall()
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def listar_todas():
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            sql = """
                SELECT c.id, c.fecha, c.hora, c.estado, c.notas,
                       u.nombre AS cliente_nombre, u.telefono AS cliente_telefono,
                       s.nombre AS servicio_nombre, s.precio, s.duracion_minutos
                FROM citas c
                INNER JOIN usuarios u ON c.usuario_id = u.id
                INNER JOIN servicios s ON c.servicio_id = s.id
                ORDER BY c.fecha ASC, c.hora ASC
            """
            cursor.execute(sql)
            return cursor.fetchall()
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def actualizar_estado(cita_id, nuevo_estado):
        estados_validos = {"pendiente", "confirmada", "completada", "cancelada"}
        if nuevo_estado not in estados_validos:
            return False

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            sql = "UPDATE citas SET estado = %s WHERE id = %s"
            cursor.execute(sql, (nuevo_estado, cita_id))
            conn.commit()
            return cursor.rowcount > 0
        finally:
            cursor.close()
            conn.close()