from flask import (Blueprint, abort, flash, redirect, render_template,
                   request, session, url_for)

from app import mysql
from app.auth.routes import login_required
from app.models import log_accion

pacientes_bp = Blueprint('pacientes', __name__)


# ---------------------------------------------------------------------------
# Helpers de permisos
# ---------------------------------------------------------------------------

def puede_crear():
    return session.get('user_rol') in ('ADMIN', 'RECEPCIONISTA')


def puede_editar():
    return session.get('user_rol') in ('ADMIN', 'RECEPCIONISTA')


def puede_eliminar():
    return session.get('user_rol') == 'ADMIN'


# ---------------------------------------------------------------------------
# Lista de pacientes
# ---------------------------------------------------------------------------

@pacientes_bp.route('/')
@login_required
def lista():
    cur = mysql.connection.cursor()
    rol = session.get('user_rol')

    if rol == 'MEDICO':
        # Solo pacientes con citas asignadas a este médico
        cur.execute(
            """SELECT DISTINCT p.*
               FROM pacientes p
               JOIN citas c ON c.paciente_id = p.id
               WHERE c.medico_id = %s
               ORDER BY p.apellidos, p.nombre""",
            (session['user_id'],)
        )
    else:
        cur.execute("SELECT * FROM pacientes ORDER BY apellidos, nombre")

    pacientes = cur.fetchall()
    cur.close()
    return render_template('pacientes/lista.html', pacientes=pacientes)


# ---------------------------------------------------------------------------
# Detalle del paciente
# ---------------------------------------------------------------------------

@pacientes_bp.route('/<int:pid>')
@login_required
def detalle(pid):
    cur = mysql.connection.cursor()

    # Control de acceso para MEDICO
    if session.get('user_rol') == 'MEDICO':
        cur.execute(
            "SELECT COUNT(*) AS c FROM citas WHERE paciente_id=%s AND medico_id=%s",
            (pid, session['user_id'])
        )
        if cur.fetchone()['c'] == 0:
            cur.close()
            abort(403)

    cur.execute("SELECT * FROM pacientes WHERE id = %s", (pid,))
    paciente = cur.fetchone()
    if not paciente:
        cur.close()
        abort(404)

    # Historial clínico
    cur.execute(
        """SELECT h.*, u.nombre AS med_nombre, u.apellidos AS med_apellidos
           FROM historial_clinico h
           JOIN usuarios u ON h.medico_id = u.id
           WHERE h.paciente_id = %s
           ORDER BY h.fecha DESC""",
        (pid,)
    )
    historial = cur.fetchall()

    # Próximas citas
    cur.execute(
        """SELECT c.*, u.nombre AS med_nombre, e.nombre AS esp_nombre
           FROM citas c
           JOIN usuarios u ON c.medico_id = u.id
           JOIN especialidades e ON c.especialidad_id = e.id
           WHERE c.paciente_id = %s AND c.estado IN ('PENDIENTE','CONFIRMADA')
           ORDER BY c.fecha_hora""",
        (pid,)
    )
    proximas_citas = cur.fetchall()
    cur.close()

    return render_template(
        'pacientes/detalle.html',
        paciente=paciente,
        historial=historial,
        proximas_citas=proximas_citas,
    )


# ---------------------------------------------------------------------------
# Crear paciente
# ---------------------------------------------------------------------------

@pacientes_bp.route('/nuevo', methods=['GET', 'POST'])
@login_required
def nuevo():
    if not puede_crear():
        abort(403)

    if request.method == 'POST':
        nombre          = request.form['nombre'].strip()
        apellidos       = request.form['apellidos'].strip()
        dni             = request.form['dni'].strip().upper()
        fecha_nacimiento = request.form['fecha_nacimiento']
        telefono        = request.form.get('telefono', '').strip()
        email           = request.form.get('email', '').strip()
        direccion       = request.form.get('direccion', '').strip()
        alergias        = request.form.get('alergias', '').strip()

        cur = mysql.connection.cursor()
        # Validar DNI único
        cur.execute("SELECT id FROM pacientes WHERE dni = %s", (dni,))
        if cur.fetchone():
            cur.close()
            flash('Ya existe un paciente con ese DNI.', 'danger')
            return render_template('pacientes/form.html', paciente=None, accion='Nuevo')

        cur.execute(
            """INSERT INTO pacientes
               (nombre, apellidos, dni, fecha_nacimiento, telefono, email, direccion, alergias, created_by)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (nombre, apellidos, dni, fecha_nacimiento, telefono, email, direccion, alergias, session['user_id'])
        )
        mysql.connection.commit()
        nuevo_id = cur.lastrowid
        cur.close()

        log_accion(session['user_id'], 'CREATE_PACIENTE', 'pacientes', nuevo_id,
                   f"Paciente creado: {nombre} {apellidos} ({dni})", request.remote_addr)
        flash('Paciente registrado correctamente.', 'success')
        return redirect(url_for('pacientes.detalle', pid=nuevo_id))

    return render_template('pacientes/form.html', paciente=None, accion='Nuevo')


# ---------------------------------------------------------------------------
# Editar paciente
# ---------------------------------------------------------------------------

@pacientes_bp.route('/<int:pid>/editar', methods=['GET', 'POST'])
@login_required
def editar(pid):
    if not puede_editar():
        abort(403)

    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM pacientes WHERE id = %s", (pid,))
    paciente = cur.fetchone()
    if not paciente:
        cur.close()
        abort(404)

    if request.method == 'POST':
        nombre          = request.form['nombre'].strip()
        apellidos       = request.form['apellidos'].strip()
        dni             = request.form['dni'].strip().upper()
        fecha_nacimiento = request.form['fecha_nacimiento']
        telefono        = request.form.get('telefono', '').strip()
        email           = request.form.get('email', '').strip()
        direccion       = request.form.get('direccion', '').strip()
        alergias        = request.form.get('alergias', '').strip()

        # Validar DNI único (excepto el mismo paciente)
        cur.execute("SELECT id FROM pacientes WHERE dni = %s AND id != %s", (dni, pid))
        if cur.fetchone():
            cur.close()
            flash('Ya existe otro paciente con ese DNI.', 'danger')
            return render_template('pacientes/form.html', paciente=paciente, accion='Editar')

        cur.execute(
            """UPDATE pacientes SET nombre=%s, apellidos=%s, dni=%s,
               fecha_nacimiento=%s, telefono=%s, email=%s, direccion=%s, alergias=%s
               WHERE id=%s""",
            (nombre, apellidos, dni, fecha_nacimiento, telefono, email, direccion, alergias, pid)
        )
        mysql.connection.commit()
        cur.close()

        log_accion(session['user_id'], 'UPDATE_PACIENTE', 'pacientes', pid,
                   f"Paciente editado: {nombre} {apellidos}", request.remote_addr)
        flash('Paciente actualizado correctamente.', 'success')
        return redirect(url_for('pacientes.detalle', pid=pid))

    cur.close()
    return render_template('pacientes/form.html', paciente=paciente, accion='Editar')


# ---------------------------------------------------------------------------
# Eliminar paciente
# ---------------------------------------------------------------------------

@pacientes_bp.route('/<int:pid>/eliminar', methods=['POST'])
@login_required
def eliminar(pid):
    if not puede_eliminar():
        abort(403)

    cur = mysql.connection.cursor()
    cur.execute("SELECT nombre, apellidos FROM pacientes WHERE id = %s", (pid,))
    paciente = cur.fetchone()
    if not paciente:
        cur.close()
        abort(404)

    cur.execute("DELETE FROM pacientes WHERE id = %s", (pid,))
    mysql.connection.commit()
    cur.close()

    log_accion(session['user_id'], 'DELETE_PACIENTE', 'pacientes', pid,
               f"Paciente eliminado: {paciente['nombre']} {paciente['apellidos']}", request.remote_addr)
    flash('Paciente eliminado.', 'success')
    return redirect(url_for('pacientes.lista'))
