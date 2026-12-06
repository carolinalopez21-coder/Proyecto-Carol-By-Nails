import os
from datetime import datetime, timedelta
from functools import wraps
from dotenv import load_dotenv
from flask import (
    Flask,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
import psycopg2
from psycopg2.extras import RealDictCursor
from supabase import Client, create_client

load_dotenv()

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "carol_by_nails_clave_segura_2026")

SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")
DATABASE_URL = os.getenv("DATABASE_URL", "")

supabase: Client = (
    create_client(SUPABASE_URL, SUPABASE_KEY)
    if SUPABASE_URL and SUPABASE_KEY
    else None
)


def get_db():
    if not DATABASE_URL:
        raise RuntimeError("Falta DATABASE_URL en el archivo .env")
    return psycopg2.connect(DATABASE_URL, cursor_factory=RealDictCursor)


def a_minutos(hora_valor):
    if isinstance(hora_valor, timedelta):
        return int(hora_valor.total_seconds() // 60)
    if isinstance(hora_valor, datetime):
        return hora_valor.hour * 60 + hora_valor.minute
    partes = str(hora_valor).split(":")
    return int(partes[0]) * 60 + int(partes[1])


def obtener_servicio(servicio_id):
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM servicios WHERE id = %s", (servicio_id,))
            return cur.fetchone()
    finally:
        conn.close()


def hay_cruce_horario(fecha, hora_inicio_str, servicio_id):
    servicio = obtener_servicio(servicio_id)
    if not servicio:
        return True

    nuevo_inicio = a_minutos(hora_inicio_str)
    nuevo_fin = nuevo_inicio + int(servicio["duracion_minutos"])

    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT c.hora, s.duracion_minutos
                FROM citas c
                INNER JOIN servicios s ON c.servicio_id = s.id
                WHERE c.fecha = %s
                  AND c.estado IN ('pendiente', 'confirmada')
                """,
                (fecha,),
            )
            citas_dia = cur.fetchall()

        for cita in citas_dia:
            existente_inicio = a_minutos(cita["hora"])
            existente_fin = existente_inicio + int(cita["duracion_minutos"])
            if nuevo_inicio < existente_fin and nuevo_fin > existente_inicio:
                return True
        return False
    finally:
        conn.close()


def login_requerido(f):
    @wraps(f)
    def decorador(*args, **kwargs):
        if "usuario_id" not in session:
            flash("Inicia sesión para agendar o consultar tus citas.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)

    return decorador


def admin_requerido(f):
    @wraps(f)
    def decorador(*args, **kwargs):
        if "usuario_id" not in session:
            flash("Inicia sesión primero.", "warning")
            return redirect(url_for("login"))
        if session.get("usuario_rol") != "admin":
            flash("Acceso restringido al panel administrativo.", "danger")
            return redirect(url_for("index"))
        return f(*args, **kwargs)

    return decorador


@app.route("/")
def index():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM servicios WHERE activo = TRUE ORDER BY id ASC LIMIT 3")
            servicios_dest = cur.fetchall()
            cur.execute("SELECT * FROM productos WHERE activo = TRUE ORDER BY id ASC LIMIT 3")
            productos_dest = cur.fetchall()
    finally:
        conn.close()

    return render_template(
        "index.html",
        servicios_dest=servicios_dest,
        productos_dest=productos_dest,
    )


@app.route("/servicios")
def servicios():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM servicios WHERE activo = TRUE ORDER BY id ASC")
            lista = cur.fetchall()
    finally:
        conn.close()

    return render_template("servicios.html", lista=lista)


@app.route("/productos")
def productos():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM productos WHERE activo = TRUE ORDER BY id ASC")
            lista = cur.fetchall()
    finally:
        conn.close()

    return render_template("productos.html", lista=lista)


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        telefono = request.form.get("telefono", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not supabase:
            flash("Configura SUPABASE_URL y SUPABASE_KEY en tu archivo .env.", "danger")
            return redirect(url_for("register"))

        try:
            auth_res = supabase.auth.sign_up({"email": email, "password": password})
            user_id = auth_res.user.id if auth_res and auth_res.user else None
            if not user_id:
                flash("No se pudo completar el registro en Supabase Auth.", "danger")
                return redirect(url_for("register"))

            conn = get_db()
            try:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO perfiles (id, nombre, telefono, email, rol)
                        VALUES (%s, %s, %s, %s, 'cliente')
                        ON CONFLICT (id) DO NOTHING
                        """,
                        (str(user_id), nombre, telefono, email),
                    )
                conn.commit()
            finally:
                conn.close()

            session["usuario_id"] = str(user_id)
            session["usuario_nombre"] = nombre
            session["usuario_rol"] = "cliente"
            flash("Cuenta creada en Carol By Nails. Ya puedes agendar tu cita.", "success")
            return redirect(url_for("agendar"))
        except Exception as e:
            flash(f"Error al registrar: {e}", "danger")

    return render_template("auth/register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not supabase:
            flash("Configura SUPABASE_URL y SUPABASE_KEY en tu archivo .env.", "danger")
            return redirect(url_for("login"))

        try:
            auth_res = supabase.auth.sign_in_with_password({"email": email, "password": password})
            user_id = str(auth_res.user.id)

            conn = get_db()
            try:
                with conn.cursor() as cur:
                    cur.execute("SELECT * FROM perfiles WHERE id = %s", (user_id,))
                    perfil = cur.fetchone()
                    if not perfil:
                        cur.execute(
                            """
                            INSERT INTO perfiles (id, nombre, telefono, email, rol)
                            VALUES (%s, %s, '', %s, 'cliente')
                            RETURNING *
                            """,
                            (user_id, email.split("@")[0], email),
                        )
                        perfil = cur.fetchone()
                conn.commit()
            finally:
                conn.close()

            session["usuario_id"] = str(perfil["id"])
            session["usuario_nombre"] = perfil["nombre"]
            session["usuario_rol"] = perfil["rol"]
            flash(f"Bienvenida/o a Carol By Nails, {perfil['nombre']}.", "success")

            if perfil["rol"] == "admin":
                return redirect(url_for("dashboard"))
            return redirect(url_for("agendar"))
        except Exception as e:
            flash(f"Correo o contraseña inválidos ({e}).", "danger")

    return render_template("auth/login.html")


@app.route("/logout")
def logout():
    if supabase:
        try:
            supabase.auth.sign_out()
        except Exception:
            pass
    session.clear()
    flash("Sesión cerrada.", "info")
    return redirect(url_for("index"))


@app.route("/citas/agendar", methods=["GET", "POST"])
@login_requerido
def agendar():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM servicios WHERE activo = TRUE ORDER BY id ASC")
            lista_servicios = cur.fetchall()
    finally:
        conn.close()

    servicio_pre = request.args.get("servicio_id", type=int)

    if request.method == "POST":
        servicio_id = request.form.get("servicio_id", type=int)
        fecha = request.form.get("fecha", "").strip()
        hora = request.form.get("hora", "").strip()
        notas = request.form.get("notas", "").strip()

        if hay_cruce_horario(fecha, hora, servicio_id):
            flash("Ese horario ya está ocupado o se cruza con otra cita según la duración del servicio.", "danger")
            return redirect(url_for("agendar", servicio_id=servicio_id))

        conn = get_db()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO citas (usuario_id, servicio_id, fecha, hora, estado, notas)
                    VALUES (%s, %s, %s, %s, 'pendiente', %s)
                    """,
                    (session["usuario_id"], servicio_id, fecha, hora, notas),
                )
            conn.commit()
        finally:
            conn.close()

        flash("Cita solicitada con éxito. Queda pendiente de confirmación.", "success")
        return redirect(url_for("mis_citas"))

    return render_template(
        "citas/agendar.html",
        lista_servicios=lista_servicios,
        servicio_pre=servicio_pre,
    )


@app.route("/citas/mis-citas")
@login_requerido
def mis_citas():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT c.fecha, c.hora, c.estado, c.notas,
                       s.nombre AS servicio_nombre, s.duracion_minutos, s.precio
                FROM citas c
                INNER JOIN servicios s ON c.servicio_id = s.id
                WHERE c.usuario_id = %s
                ORDER BY c.fecha DESC, c.hora DESC
                """,
                (session["usuario_id"],),
            )
            citas_usuario = cur.fetchall()
    finally:
        conn.close()

    return render_template("citas/mis_citas.html", citas_usuario=citas_usuario)


@app.route("/dashboard", methods=["GET", "POST"])
@admin_requerido
def dashboard():
    if request.method == "POST":
        accion = request.form.get("accion")
        conn = get_db()
        try:
            with conn.cursor() as cur:
                if accion == "estado_cita":
                    cur.execute(
                        "UPDATE citas SET estado = %s WHERE id = %s",
                        (request.form.get("estado"), request.form.get("cita_id", type=int)),
                    )
                    flash("Estado de cita actualizado.", "success")
                elif accion == "nuevo_servicio":
                    cur.execute(
                        """
                        INSERT INTO servicios (nombre, descripcion, precio, duracion_minutos)
                        VALUES (%s, %s, %s, %s)
                        """,
                        (
                            request.form.get("nombre", "").strip(),
                            request.form.get("descripcion", "").strip(),
                            request.form.get("precio", type=float),
                            request.form.get("duracion_minutos", type=int) or 60,
                        ),
                    )
                    flash("Servicio agregado al catálogo.", "success")
                elif accion == "editar_servicio":
                    activo_val = request.form.get("activo") == "true"
                    cur.execute(
                        """
                        UPDATE servicios
                        SET nombre = %s,
                            precio = %s,
                            duracion_minutos = %s,
                            descripcion = %s,
                            activo = %s
                        WHERE id = %s
                        """,
                        (
                            request.form.get("nombre", "").strip(),
                            request.form.get("precio", type=float),
                            request.form.get("duracion_minutos", type=int) or 60,
                            request.form.get("descripcion", "").strip(),
                            activo_val,
                            request.form.get("servicio_id", type=int),
                        ),
                    )
                    flash("Servicio actualizado.", "success")
                elif accion == "eliminar_servicio":
                    cur.execute(
                        "DELETE FROM servicios WHERE id = %s",
                        (request.form.get("servicio_id", type=int),),
                    )
                    flash("Servicio eliminado.", "info")
                elif accion == "nuevo_producto":
                    cur.execute(
                        """
                        INSERT INTO productos (nombre, descripcion, precio, stock)
                        VALUES (%s, %s, %s, %s)
                        """,
                        (
                            request.form.get("nombre", "").strip(),
                            request.form.get("descripcion", "").strip(),
                            request.form.get("precio", type=float),
                            request.form.get("stock", type=int) or 0,
                        ),
                    )
                    flash("Producto agregado al catálogo.", "success")
                elif accion == "editar_producto":
                    activo_val = request.form.get("activo") == "true"
                    cur.execute(
                        """
                        UPDATE productos
                        SET nombre = %s,
                            precio = %s,
                            stock = %s,
                            descripcion = %s,
                            activo = %s
                        WHERE id = %s
                        """,
                        (
                            request.form.get("nombre", "").strip(),
                            request.form.get("precio", type=float),
                            request.form.get("stock", type=int) or 0,
                            request.form.get("descripcion", "").strip(),
                            activo_val,
                            request.form.get("producto_id", type=int),
                        ),
                    )
                    flash("Producto actualizado.", "success")
                elif accion == "eliminar_producto":
                    cur.execute(
                        "DELETE FROM productos WHERE id = %s",
                        (request.form.get("producto_id", type=int),),
                    )
                    flash("Producto eliminado.", "info")
            conn.commit()
        finally:
            conn.close()
        return redirect(url_for("dashboard"))

    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT c.id, c.fecha, c.hora, c.estado, c.notas,
                       p.nombre AS cliente_nombre, p.telefono AS cliente_telefono,
                       s.nombre AS servicio_nombre, s.duracion_minutos
                FROM citas c
                INNER JOIN perfiles p ON c.usuario_id = p.id
                INNER JOIN servicios s ON c.servicio_id = s.id
                ORDER BY c.fecha ASC, c.hora ASC
                """
            )
            todas_citas = cur.fetchall()
            cur.execute("SELECT * FROM servicios ORDER BY id ASC")
            todos_servicios = cur.fetchall()
            cur.execute("SELECT * FROM productos ORDER BY id ASC")
            todos_productos = cur.fetchall()
    finally:
        conn.close()

    return render_template(
        "dashboard/dashboard.html",
        todas_citas=todas_citas,
        todos_servicios=todos_servicios,
        todos_productos=todos_productos,
    )


def obtener_producto(producto_id):
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM productos WHERE id = %s AND activo = TRUE", (producto_id,))
            return cur.fetchone()
    finally:
        conn.close()


def obtener_resumen_carrito():
    carrito = session.get("carrito", {})
    items = []
    total = 0.0
    total_cantidad = 0

    for prod_id_str, cantidad in list(carrito.items()):
        try:
            prod_id = int(prod_id_str)
            cant = int(cantidad)
        except (ValueError, TypeError):
            continue

        if cant <= 0:
            continue

        producto = obtener_producto(prod_id)
        if not producto:
            carrito.pop(prod_id_str, None)
            continue

        precio = float(producto["precio"])
        subtotal = precio * cant
        total += subtotal
        total_cantidad += cant

        items.append({
            "id": producto["id"],
            "nombre": producto["nombre"],
            "descripcion": producto.get("descripcion", ""),
            "precio": precio,
            "stock": producto.get("stock", 0),
            "cantidad": cant,
            "subtotal": subtotal,
        })

    session["carrito"] = carrito
    return items, total, total_cantidad


@app.route("/carrito")
def ver_carrito():
    items, total, total_cantidad = obtener_resumen_carrito()
    return render_template(
        "carrito.html",
        items=items,
        total=total,
        total_cantidad=total_cantidad,
    )


@app.route("/carrito/agregar/<int:producto_id>", methods=["POST"])
def agregar_al_carrito(producto_id):
    producto = obtener_producto(producto_id)
    if not producto:
        flash("El producto no está disponible.", "danger")
        return redirect(url_for("productos"))

    cantidad = request.form.get("cantidad", type=int) or 1
    if cantidad < 1:
        cantidad = 1

    stock = int(producto.get("stock") or 0)
    if stock > 0 and cantidad > stock:
        cantidad = stock
        flash(f"Solo hay {stock} unidades disponibles de {producto['nombre']}.", "warning")

    carrito = session.get("carrito", {})
    clave = str(producto_id)
    nueva_cantidad = int(carrito.get(clave, 0)) + cantidad

    if stock > 0 and nueva_cantidad > stock:
        nueva_cantidad = stock
        flash(f"Alcanzaste el límite de stock ({stock}) para {producto['nombre']}.", "warning")

    carrito[clave] = nueva_cantidad
    session["carrito"] = carrito
    session.modified = True

    flash(f"Agregaste '{producto['nombre']}' al carrito.", "success")
    return redirect(request.referrer or url_for("productos"))


@app.route("/carrito/actualizar/<int:producto_id>", methods=["POST"])
def actualizar_carrito(producto_id):
    cantidad = request.form.get("cantidad", type=int)
    carrito = session.get("carrito", {})
    clave = str(producto_id)

    if cantidad is None or cantidad <= 0:
        carrito.pop(clave, None)
        flash("Producto eliminado del carrito.", "info")
    else:
        producto = obtener_producto(producto_id)
        stock = int(producto.get("stock") or 0) if producto else 0
        if stock > 0 and cantidad > stock:
            cantidad = stock
            flash(f"Cantidad ajustada al stock disponible ({stock}).", "warning")
        carrito[clave] = cantidad
        flash("Cantidad actualizada.", "success")

    session["carrito"] = carrito
    session.modified = True
    return redirect(url_for("ver_carrito"))


@app.route("/carrito/eliminar/<int:producto_id>", methods=["POST"])
def eliminar_del_carrito(producto_id):
    carrito = session.get("carrito", {})
    carrito.pop(str(producto_id), None)
    session["carrito"] = carrito
    session.modified = True
    flash("Producto quitado del carrito.", "info")
    return redirect(url_for("ver_carrito"))


@app.route("/carrito/vaciar", methods=["POST"])
def vaciar_carrito():
    session.pop("carrito", None)
    session.modified = True
    flash("El carrito se vació.", "info")
    return redirect(url_for("ver_carrito"))


if __name__ == "__main__":
    app.run(debug=True)