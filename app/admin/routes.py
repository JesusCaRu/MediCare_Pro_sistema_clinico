import os
import uuid

from flask import (Blueprint, abort, current_app, flash, redirect,
                   render_template, request, session, url_for)
from werkzeug.security import generate_password_hash
from werkzeug.utils import secure_filename

from app import mysql
from app.auth.routes import admin_required
from app.models import get_all_roles, log_accion

admin_bp = Blueprint('admin', __name__)


def allowed_file(filename):
    return (
        '.' in filename
        and filename.rsplit('.', 1)[1].lower()
        in current_app.config['ALLOWED_EXTENSIONS']
    )


def save_foto(file):
    """Guarda la foto subida y retorna el nombre del fichero, o None."""
    if file and file.filename and allowed_file(file.filename):
        ext = file.filename.rsplit('.', 1)[1].lower()
        filename = secure_filename(f"{uuid.uuid4().hex}.{ext}")
        file.save(os.path.join(current_app.config['UPLOAD_FOLDER'], filename))
        return filename
    return None


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------

@admin_bp.route('/dashboard')
@admin_required
def dashboard():
    cur = mysql.connection.cursor()

    cur.execute("SELECT COUNT(*) AS total FROM usuarios WHERE activo = TRUE")
    total_usuarios = cur.fetchone()['total']

    cur.execute("SELECT COUNT(*) AS total FROM pacientes")
    total_pacientes = cur.fetchone()['total']

    cur.execute("SELECT COUNT(*) AS total FROM citas WHERE DATE(fecha_hora) = CURDATE()")
    citas_hoy = cur.fetchone()['total']

    cur.execute("SELECT COUNT(*) AS total FROM citas WHERE estado = 'PENDIENTE'")
    citas_pendientes = cur.fetchone()['total']

    cur.execute(
        """SELECT c.*, p.nombre AS pac_nombre, p.apellidos AS pac_apellidos,
                  u.nombre AS med_nombre, e.nombre AS especialidad_nombre
           FROM citas c
           JOIN pacientes p   ON c.paciente_id    = p.id
           JOIN usuarios  u   ON c.medico_id       = u.id
           JOIN especialidades e ON c.especialidad_id = e.id
           ORDER BY c.created_at DESC LIMIT 5"""
    )
    ultimas_citas = cur.fetchall()

    cur.execute(
        """SELECT a.*, u.email AS usuario_email
           FROM audit_log a
           LEFT JOIN usuarios u ON a.usuario_id = u.id
           ORDER BY a.timestamp DESC LIMIT 5"""
    )
    ultimos_logs = cur.fetchall()

    cur.close()
    return render_template(
        'admin/dashboard.html',
        total_usuarios=total_usuarios,
        total_pacientes=total_pacientes,
        citas_hoy=citas_hoy,
        citas_pendientes=citas_pendientes,
        ultimas_citas=ultimas_citas,
        ultimos_logs=ultimos_logs,
    )


# ---------------------------------------------------------------------------
# CRUD Usuarios
# ---------------------------------------------------------------------------

@admin_bp.route('/usuarios')
@admin_required
def usuarios():
    cur = mysql.connection.cursor()
    cur.execute(
        """SELECT u.*, r.nombre AS rol_nombre
           FROM usuarios u JOIN roles r ON u.rol_id = r.id
           ORDER BY u.id"""
    )
    usuarios = cur.fetchall()
    cur.close()
    return render_template('admin/usuarios.html', usuarios=usuarios)


@admin_bp.route('/usuarios/nuevo', methods=['GET', 'POST'])
@admin_required
def usuario_nuevo():
    roles = get_all_roles()
    if request.method == 'POST':
        nombre    = request.form['nombre'].strip()
        apellidos = request.form['apellidos'].strip()
        email     = request.form['email'].strip()
        password  = request.form['password']
        rol_id    = request.form['rol_id']
        activo    = 1 if request.form.get('activo') else 0
        foto      = save_foto(request.files.get('foto'))

        password_hash = generate_password_hash(password)

        cur = mysql.connection.cursor()
        cur.execute(
            """INSERT INTO usuarios (nombre, apellidos, email, password_hash, rol_id, activo, foto)
               VALUES (%s, %s, %s, %s, %s, %s, %s)""",
            (nombre, apellidos, email, password_hash, rol_id, activo, foto)
        )
        mysql.connection.commit()
        nuevo_id = cur.lastrowid
        cur.close()

        log_accion(session['user_id'], 'CREATE_USUARIO', 'usuarios', nuevo_id,
                   f"Usuario creado: {email}", request.remote_addr)
        flash('Usuario creado correctamente.', 'success')
        return redirect(url_for('admin.usuarios'))

    return render_template('admin/usuario_form.html', usuario=None, roles=roles, accion='Nuevo')


@admin_bp.route('/usuarios/<int:uid>/editar', methods=['GET', 'POST'])
@admin_required
def usuario_editar(uid):
    roles = get_all_roles()
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM usuarios WHERE id = %s", (uid,))
    usuario = cur.fetchone()
    if not usuario:
        cur.close()
        abort(404)

    if request.method == 'POST':
        nombre    = request.form['nombre'].strip()
        apellidos = request.form['apellidos'].strip()
        email     = request.form['email'].strip()
        password  = request.form.get('password', '')
        rol_id    = request.form['rol_id']
        activo    = 1 if request.form.get('activo') else 0
        nueva_foto = save_foto(request.files.get('foto'))
        foto      = nueva_foto if nueva_foto else usuario.get('foto')

        if password:
            password_hash = generate_password_hash(password)
            cur.execute(
                """UPDATE usuarios SET nombre=%s, apellidos=%s, email=%s,
                          password_hash=%s, rol_id=%s, activo=%s, foto=%s
                   WHERE id=%s""",
                (nombre, apellidos, email, password_hash, rol_id, activo, foto, uid)
            )
        else:
            cur.execute(
                """UPDATE usuarios SET nombre=%s, apellidos=%s, email=%s,
                          rol_id=%s, activo=%s, foto=%s
                   WHERE id=%s""",
                (nombre, apellidos, email, rol_id, activo, foto, uid)
            )
        mysql.connection.commit()
        cur.close()

        log_accion(session['user_id'], 'UPDATE_USUARIO', 'usuarios', uid,
                   f"Usuario actualizado: {email}", request.remote_addr)
        flash('Usuario actualizado correctamente.', 'success')
        return redirect(url_for('admin.usuarios'))

    cur.close()
    return render_template('admin/usuario_form.html', usuario=usuario, roles=roles, accion='Editar')


@admin_bp.route('/usuarios/<int:uid>/eliminar', methods=['POST'])
@admin_required
def usuario_eliminar(uid):
    if uid == session['user_id']:
        flash('No puedes eliminarte a ti mismo.', 'danger')
        return redirect(url_for('admin.usuarios'))

    cur = mysql.connection.cursor()
    cur.execute("SELECT email FROM usuarios WHERE id = %s", (uid,))
    usuario = cur.fetchone()
    if not usuario:
        cur.close()
        abort(404)

    cur.execute("DELETE FROM usuarios WHERE id = %s", (uid,))
    mysql.connection.commit()
    cur.close()

    log_accion(session['user_id'], 'DELETE_USUARIO', 'usuarios', uid,
               f"Usuario eliminado: {usuario['email']}", request.remote_addr)
    flash('Usuario eliminado.', 'success')
    return redirect(url_for('admin.usuarios'))


# ---------------------------------------------------------------------------
# Logs de auditoría
# ---------------------------------------------------------------------------

@admin_bp.route('/logs')
@admin_required
def logs():
    page     = request.args.get('page', 1, type=int)
    per_page = 20
    offset   = (page - 1) * per_page

    cur = mysql.connection.cursor()
    cur.execute("SELECT COUNT(*) AS total FROM audit_log")
    total = cur.fetchone()['total']

    cur.execute(
        """SELECT a.*, u.email AS usuario_email
           FROM audit_log a
           LEFT JOIN usuarios u ON a.usuario_id = u.id
           ORDER BY a.timestamp DESC
           LIMIT %s OFFSET %s""",
        (per_page, offset)
    )
    registros = cur.fetchall()
    cur.close()

    total_pages = (total + per_page - 1) // per_page
    return render_template(
        'admin/logs.html',
        registros=registros,
        page=page,
        total_pages=total_pages,
    )


# ---------------------------------------------------------------------------
# CRUD Especialidades
# ---------------------------------------------------------------------------

@admin_bp.route('/especialidades')
@admin_required
def especialidades():
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM especialidades ORDER BY nombre")
    especialidades = cur.fetchall()
    cur.close()
    return render_template('admin/especialidades.html', especialidades=especialidades)


@admin_bp.route('/especialidades/nuevo', methods=['POST'])
@admin_required
def especialidad_nueva():
    nombre      = request.form['nombre'].strip()
    descripcion = request.form.get('descripcion', '').strip()
    cur = mysql.connection.cursor()
    cur.execute(
        "INSERT INTO especialidades (nombre, descripcion) VALUES (%s, %s)",
        (nombre, descripcion)
    )
    mysql.connection.commit()
    nuevo_id = cur.lastrowid
    cur.close()
    log_accion(session['user_id'], 'CREATE_ESPECIALIDAD', 'especialidades', nuevo_id,
               f"Especialidad creada: {nombre}", request.remote_addr)
    flash('Especialidad creada.', 'success')
    return redirect(url_for('admin.especialidades'))


@admin_bp.route('/especialidades/<int:eid>/editar', methods=['POST'])
@admin_required
def especialidad_editar(eid):
    nombre      = request.form['nombre'].strip()
    descripcion = request.form.get('descripcion', '').strip()
    activa      = 1 if request.form.get('activa') else 0
    cur = mysql.connection.cursor()
    cur.execute(
        "UPDATE especialidades SET nombre=%s, descripcion=%s, activa=%s WHERE id=%s",
        (nombre, descripcion, activa, eid)
    )
    mysql.connection.commit()
    cur.close()
    log_accion(session['user_id'], 'UPDATE_ESPECIALIDAD', 'especialidades', eid,
               f"Especialidad actualizada: {nombre}", request.remote_addr)
    flash('Especialidad actualizada.', 'success')
    return redirect(url_for('admin.especialidades'))


@admin_bp.route('/especialidades/<int:eid>/eliminar', methods=['POST'])
@admin_required
def especialidad_eliminar(eid):
    cur = mysql.connection.cursor()
    cur.execute("SELECT COUNT(*) AS total FROM citas WHERE especialidad_id = %s", (eid,))
    if cur.fetchone()['total'] > 0:
        cur.close()
        flash('No se puede eliminar: tiene citas asociadas.', 'danger')
        return redirect(url_for('admin.especialidades'))
    cur.execute("DELETE FROM especialidades WHERE id = %s", (eid,))
    mysql.connection.commit()
    cur.close()
    log_accion(session['user_id'], 'DELETE_ESPECIALIDAD', 'especialidades', eid,
               "Especialidad eliminada", request.remote_addr)
    flash('Especialidad eliminada.', 'success')
    return redirect(url_for('admin.especialidades'))
