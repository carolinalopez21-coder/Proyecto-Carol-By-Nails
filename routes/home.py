from flask import Blueprint, render_template
from models.servicio_model import ServicioModel
from models.producto_model import ProductoModel

home_bp = Blueprint("home", __name__)


@home_bp.route("/")
def index():
    servicios_destacados = ServicioModel.listar_activos()[:3]
    productos_destacados = ProductoModel.listar_activos()[:3]
    return render_template(
        "index.html",
        servicios=servicios_destacados,
        productos=productos_destacados,
    )


@home_bp.route("/servicios")
def servicios():
    lista_servicios = ServicioModel.listar_activos()
    return render_template("servicios.html", servicios=lista_servicios)


@home_bp.route("/productos")
def productos():
    lista_productos = ProductoModel.listar_activos()
    return render_template("productos.html", productos=lista_productos)
    