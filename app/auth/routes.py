from functools import wraps

from flask import (Blueprint, abort, flash, redirect, render_template,
                   request, session, url_for)
from werkzeug.security import check_password_hash

from app import mysql
from app.models import log_accion

auth_bp = Blueprint('auth', __name__)


# ---------------------------------------------------------------------------
# Decoradores de protección
# ---------------------------------------------------------------------------

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Debes iniciar sesión para acceder a esta página.', 'warning')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('auth.login'))
        if session.get('user_rol') != 'ADMIN':
            abort(403)
        return f(*args, **kwargs)
    return decorated


# ---------------------------------------------------------------------------
# Rutas
# ---------------------------------------------------------------------------

@auth_bp.route('/')
@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    # Si ya hay sesión activa, redirige al dashboard correspondiente
    if 'user_id' in session:
        if session.get('user_rol') == 'ADMIN':
            return redirect(url_for('admin.dashboard'))
        return redirect(url_for('pacientes.lista'))

    if request.method == 'POST':
        email    = request.form.get('email', '').strip()
        password = request.form.get('password', '')

        cur = mysql.connection.cursor()
        cur.execute(
            "SELECT u.*, r.nombre AS rol_nombre FROM usuarios u "
            "JOIN roles r ON u.rol_id = r.id "
            "WHERE u.email = %s AND u.activo = TRUE",
            (email,)
        )
        user = cur.fetchone()
        cur.close()

        if user and check_password_hash(user['password_hash'], password):
            session.permanent = False
            session['user_id']      = user['id']
            session['user_nombre']  = user['nombre']
            session['user_email']   = user['email']
            session['user_rol']     = user['rol_nombre']
            session['user_rol_id']  = user['rol_id']
            session['user_foto']    = user.get('foto')

            log_accion(
                usuario_id=user['id'],
                accion='LOGIN',
                tabla='usuarios',
                registro_id=user['id'],
                detalle=f"Inicio de sesión correcto: {email}",
                ip=request.remote_addr
            )

            if user['rol_nombre'] == 'ADMIN':
                return redirect(url_for('admin.dashboard'))
            return redirect(url_for('pacientes.lista'))
        else:
            flash('Email o contraseña incorrectos.', 'danger')
            return redirect(url_for('auth.login'))

    return render_template('auth/login.html')


@auth_bp.route('/logout')
def logout():
    if 'user_id' in session:
        log_accion(
            usuario_id=session['user_id'],
            accion='LOGOUT',
            tabla='usuarios',
            registro_id=session['user_id'],
            detalle=f"Cierre de sesión: {session.get('user_email')}",
            ip=request.remote_addr
        )
    session.clear()
    flash('Has cerrado sesión correctamente.', 'info')
    return redirect(url_for('auth.login'))
