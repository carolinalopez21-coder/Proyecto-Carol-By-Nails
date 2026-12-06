from functools import wraps
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from models.cita_model import CitaModel
from models.servicio_model import ServicioModel
from models.producto_model import ProductoModel

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/dashboard")


def admin_requerido(f):
    @wraps(f)
    def decorador(*args, **kwargs):
        if "usuario_id" not in session:
            flash("Inicia sesión primero.", "warning")
            return redirect(url_for("auth.login"))
        if session.get("usuario_rol") != "admin":
            flash("No tienes permisos para acceder al panel administrativo.", "danger")
            return redirect(url_for("home.index"))
        return f(*args, **kwargs)
    return decorador


@dashboard_bp.route("/")
@admin_requerido
def index():
    todas_citas = CitaModel.listar_todas()
    servicios = ServicioModel.listar_todos()
    productos = ProductoModel.listar_todos()

    resumen = {
        "total_citas": len(todas_citas),
        "pendientes": sum(1 for c in todas_citas if c["estado"] == "pendiente"),
        "confirmadas": sum(1 for c in todas_citas if c["estado"] == "confirmada"),
        "total_servicios": len(servicios),
        "total_productos": len(productos),
    }
    return render_template("dashboard/index.html", resumen=resumen, citas=todas_citas[:5])


@dashboard_bp.route("/citas")
@admin_requerido
def gestionar_citas():
    citas = CitaModel.listar_todas()
    return render_template("dashboard/gestionar_citas.html", citas=citas)


@dashboard_bp.route("/citas/<int:cita_id>/estado", methods=["POST"])
@admin_requerido
def cambiar_estado_cita(cita_id):
    nuevo_estado = request.form.get("estado", "").strip()
    if CitaModel.actualizar_estado(cita_id, nuevo_estado):
        flash(f"Estado de la cita #{cita_id} actualizado a '{nuevo_estado}'.", "success")
    else:
        flash("No se pudo actualizar el estado de la cita.", "danger")
    return redirect(url_for("dashboard.gestionar_citas"))


@dashboard_bp.route("/inventario", methods=["GET", "POST"])
@admin_requerido
def inventario():
    if request.method == "POST":
        tipo = request.form.get("tipo_item")
        nombre = request.form.get("nombre", "").strip()
        descripcion = request.form.get("descripcion", "").strip()
        precio = request.form.get("precio", type=float)

        if not nombre or precio is None:
            flash("El nombre y el precio son obligatorios.", "warning")
            return redirect(url_for("dashboard.inventario"))

        if tipo == "servicio":
            duracion = request.form.get("duracion_minutos", type=int) or 60
            ServicioModel.crear(nombre, descripcion, precio, duracion)
            flash("Servicio agregado al catálogo.", "success")
        elif tipo == "producto":
            stock = request.form.get("stock", type=int) or 0
            ProductoModel.crear(nombre, descripcion, precio, stock)
            flash("Producto agregado al catálogo.", "success")

        return redirect(url_for("dashboard.inventario"))

    servicios = ServicioModel.listar_todos()
    productos = ProductoModel.listar_todos()
    return render_template("dashboard/inventario.html", servicios=servicios, productos=productos)
    