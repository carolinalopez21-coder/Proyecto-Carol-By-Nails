from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from models.usuario_model import UsuarioModel

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        usuario = UsuarioModel.buscar_por_email(email)
        if usuario and UsuarioModel.verificar_password(usuario["password_hash"], password):
            session["usuario_id"] = usuario["id"]
            session["usuario_nombre"] = usuario["nombre"]
            session["usuario_rol"] = usuario["rol"]
            flash(f"Bienvenida/o, {usuario['nombre']}.", "success")

            if usuario["rol"] == "admin":
                return redirect(url_for("dashboard.index"))
            return redirect(url_for("citas.agendar"))

        flash("Correo o contraseña incorrectos.", "danger")

    return render_template("auth/login.html")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        telefono = request.form.get("telefono", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        if not nombre or not telefono or not email or not password:
            flash("Completa todos los campos para registrarte.", "warning")
            return render_template("auth/register.html")

        if UsuarioModel.buscar_por_email(email):
            flash("Ese correo ya está registrado.", "warning")
            return render_template("auth/register.html")

        nuevo_id = UsuarioModel.crear(nombre, telefono, email, password, rol="cliente")
        session["usuario_id"] = nuevo_id
        session["usuario_nombre"] = nombre
        session["usuario_rol"] = "cliente"
        flash("Cuenta creada. Ya puedes agendar tu cita en Carolina By Nail.", "success")
        return redirect(url_for("citas.agendar"))

    return render_template("auth/register.html")


@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("Sesión cerrada.", "info")
    return redirect(url_for("home.index"))
    