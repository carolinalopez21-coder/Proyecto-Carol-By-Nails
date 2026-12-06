from functools import wraps
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from models.cita_model import CitaModel
from models.servicio_model import ServicioModel

citas_bp = Blueprint("citas", __name__, url_prefix="/citas")


def login_requerido(f):
    @wraps(f)
    def decorador(*args, **kwargs):
        if "usuario_id" not in session:
            flash("Inicia sesión para agendar o consultar tus citas.", "warning")
            return redirect(url_for("auth.login"))
        return f(*args, **kwargs)
    return decorador


@citas_bp.route("/agendar", methods=["GET", "POST"])
@login_requerido
def agendar():
    servicios = ServicioModel.listar_activos()
    servicio_preseleccionado = request.args.get("servicio_id", type=int)

    if request.method == "POST":
        servicio_id = request.form.get("servicio_id", type=int)
        fecha = request.form.get("fecha", "").strip()
        hora = request.form.get("hora", "").strip()
        notas = request.form.get("notas", "").strip()

        if not servicio_id or not fecha or not hora:
            flash("Selecciona un servicio, una fecha y una hora.", "warning")
            return render_template(
                "citas/agendar.html",
                servicios=servicios,
                servicio_preseleccionado=servicio_id,
            )

        if CitaModel.hay_cruce_horario(fecha, hora, servicio_id):
            flash("Ese horario ya está ocupado o se cruza con otra cita. Elige otra hora.", "danger")
            return render_template(
                "citas/agendar.html",
                servicios=servicios,
                servicio_preseleccionado=servicio_id,
            )

        CitaModel.crear(
            usuario_id=session["usuario_id"],
            servicio_id=servicio_id,
            fecha=fecha,
            hora=hora,
            notas=notas,
        )
        flash("Cita solicitada con éxito. Queda pendiente de confirmación.", "success")
        return redirect(url_for("citas.mis_citas"))

    return render_template(
        "citas/agendar.html",
        servicios=servicios,
        servicio_preseleccionado=servicio_preseleccionado,
    )


@citas_bp.route("/mis-citas")
@login_requerido
def mis_citas():
    citas = CitaModel.listar_por_usuario(session["usuario_id"])
    return render_template("citas/mis_citas.html", citas=citas)
    