from flask import flash, redirect, render_template, request, session, url_for
from mysql.connector import IntegrityError, Error as MySQLError

from app import app
from controllers.funciones_home import (
    actualizarArea,
    dataReportes,
    eliminarArea,
    eliminarUsuario,
    generarReporteExcel,
    guardarArea,
    lastAccessBD,
    lista_areasBD,
    lista_usuariosBD,
)
from controllers.funciones_login import dataLoginSesion


def _is_admin():
    return session.get("conectado") and session.get("rol") == "admin"


@app.route("/lista-de-areas", methods=["GET"])
def lista_areas():
    if not _is_admin():
        flash("Solo un administrador puede gestionar las áreas.", "error")
        return redirect(url_for("inicio"))
    return render_template(
        "public/usuarios/lista_areas.html",
        areas=lista_areasBD(),
        dataLogin=dataLoginSesion(),
    )


@app.route("/lista-de-usuarios", methods=["GET"])
def usuarios():
    if not _is_admin():
        flash("Solo un administrador puede gestionar los usuarios.", "error")
        return redirect(url_for("inicio"))
    return render_template(
        "public/usuarios/lista_usuarios.html",
        resp_usuariosBD=lista_usuariosBD(),
        dataLogin=dataLoginSesion(),
    )


@app.route("/borrar-usuario/<int:id>", methods=["GET"])
def borrarUsuario(id):
    if not _is_admin():
        flash("Solo un administrador puede eliminar usuarios.", "error")
        return redirect(url_for("inicio"))
    if id == session.get("id"):
        flash("No puedes eliminar tu propia cuenta.", "error")
        return redirect(url_for("usuarios"))

    try:
        if eliminarUsuario(id):
            flash("El usuario fue eliminado correctamente.", "success")
        else:
            flash("No se encontró el usuario.", "error")
    except MySQLError as error:
        app.logger.error("No se pudo eliminar el usuario: %s", error)
        flash("No se pudo eliminar el usuario.", "error")
    return redirect(url_for("usuarios"))


@app.route("/borrar-area/<int:id_area>", methods=["GET"])
def borrarArea(id_area):
    if not _is_admin():
        flash("Solo un administrador puede eliminar áreas.", "error")
        return redirect(url_for("inicio"))
    try:
        if eliminarArea(id_area):
            flash("El área fue eliminada correctamente.", "success")
        else:
            flash("No se encontró el área.", "error")
    except MySQLError as error:
        app.logger.error("No se pudo eliminar el área: %s", error)
        flash("No se pudo eliminar el área.", "error")
    return redirect(url_for("lista_areas"))


@app.route("/descargar-informe-accesos", methods=["GET"])
def reporteBD():
    if not session.get("conectado"):
        flash("Primero debes iniciar sesión.", "error")
        return redirect(url_for("inicio"))
    return generarReporteExcel()


@app.route("/reporte-accesos", methods=["GET"])
def reporteAccesos():
    if not session.get("conectado"):
        flash("Primero debes iniciar sesión.", "error")
        return redirect(url_for("inicio"))
    return render_template(
        "public/perfil/reportes.html",
        reportes=dataReportes(),
        lastAccess=lastAccessBD(session["id"]),
        dataLogin=dataLoginSesion(),
    )


@app.route("/crear-area", methods=["POST"])
def crearArea():
    if not _is_admin():
        flash("Solo un administrador puede crear áreas.", "error")
        return redirect(url_for("inicio"))

    area_name = request.form.get("nombre_area", "").strip()
    if not area_name:
        flash("El nombre del área es obligatorio.", "error")
        return redirect(url_for("lista_areas"))
    try:
        guardarArea(area_name)
        flash("El área fue creada correctamente.", "success")
    except IntegrityError:
        flash("Ya existe un área con ese nombre.", "error")
    except MySQLError as error:
        app.logger.error("No se pudo crear el área: %s", error)
        flash("No se pudo crear el área.", "error")
    return redirect(url_for("lista_areas"))


@app.route("/actualizar-area", methods=["POST"])
def updateArea():
    if not _is_admin():
        flash("Solo un administrador puede actualizar áreas.", "error")
        return redirect(url_for("inicio"))

    area_name = request.form.get("nombre_area", "").strip()
    area_id = request.form.get("id_area", "")
    if not area_name or not area_id.isdigit():
        flash("Revisa los datos del área.", "error")
        return redirect(url_for("lista_areas"))
    try:
        if actualizarArea(area_id, area_name):
            flash("El área fue actualizada correctamente.", "success")
        else:
            flash("No se encontró el área.", "error")
    except IntegrityError:
        flash("Ya existe un área con ese nombre.", "error")
    except MySQLError as error:
        app.logger.error("No se pudo actualizar el área: %s", error)
        flash("No se pudo actualizar el área.", "error")
    return redirect(url_for("lista_areas"))
