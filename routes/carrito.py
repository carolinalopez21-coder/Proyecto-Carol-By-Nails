from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from utils.db import get_db

carrito_bp = Blueprint("carrito", __name__, url_prefix="/carrito")


def obtener_producto(producto_id):
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM productos WHERE id = %s AND activo = TRUE",
                (producto_id,),
            )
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


@carrito_bp.route("/")
def ver_carrito():
    items, total, total_cantidad = obtener_resumen_carrito()
    return render_template(
        "carrito.html",
        items=items,
        total=total,
        total_cantidad=total_cantidad,
    )


@carrito_bp.route("/agregar/<int:producto_id>", methods=["POST"])
def agregar(producto_id):
    producto = obtener_producto(producto_id)
    if not producto:
        flash("El producto no está disponible.", "danger")
        return redirect(request.referrer or "/")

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
    return redirect(request.referrer or url_for("carrito.ver_carrito"))


@carrito_bp.route("/actualizar/<int:producto_id>", methods=["POST"])
def actualizar(producto_id):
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
    return redirect(url_for("carrito.ver_carrito"))


@carrito_bp.route("/eliminar/<int:producto_id>", methods=["POST"])
def eliminar(producto_id):
    carrito = session.get("carrito", {})
    carrito.pop(str(producto_id), None)
    session["carrito"] = carrito
    session.modified = True
    flash("Producto quitado del carrito.", "info")
    return redirect(url_for("carrito.ver_carrito"))


@carrito_bp.route("/vaciar", methods=["POST"])
def vaciar():
    session.pop("carrito", None)
    session.modified = True
    flash("El carrito se vació.", "info")
    return redirect(url_for("carrito.ver_carrito"))