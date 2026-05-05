from flask import Blueprint, render_template, request, redirect, url_for, flash, session, abort
from app import mysql
from app.auth.routes import login_required
from app.models import log_accion, get_all_medicos, get_all_especialidades

citas_bp = Blueprint('citas', __name__)

# ---------------------------------------------------------------------------
# Helpers de permisos
# ---------------------------------------------------------------------------

def puede_gestionar():
    return session.get('user_rol') in ('ADMIN', 'RECEPCIONISTA')

# ---------------------------------------------------------------------------
# Lista de citas
# ---------------------------------------------------------------------------

@citas_bp.route('/')
@login_required
def lista():
    cur = mysql.connection.cursor()
    rol = session.get('user_rol')

    # Filtros
    estado = request.args.get('estado')
    medico_id = request.args.get('medico_id')
    fecha = request.args.get('fecha')

    query = """
        SELECT c.*, p.nombre AS pac_nombre, p.apellidos AS pac_apellidos,
               u.nombre AS med_nombre, e.nombre AS esp_nombre
        FROM citas c
        JOIN pacientes p ON c.paciente_id = p.id
        JOIN usuarios u ON c.medico_id = u.id
        JOIN especialidades e ON c.especialidad_id = e.id
        WHERE 1=1
    """
    params = []

    if rol == 'MEDICO':
        query += " AND c.medico_id = %s"
        params.append(session['user_id'])
    else:
        if medico_id:
            query += " AND c.medico_id = %s"
            params.append(medico_id)

    if estado:
        query += " AND c.estado = %s"
        params.append(estado)
    
    if fecha:
        query += " AND DATE(c.fecha_hora) = %s"
        params.append(fecha)

    query += " ORDER BY c.fecha_hora DESC"

    cur.execute(query, tuple(params))
    citas = cur.fetchall()
    
    medicos = get_all_medicos() if rol != 'MEDICO' else []
    
    cur.close()
    return render_template('citas/lista.html', citas=citas, medicos=medicos, 
                           estado_actual=estado, medico_actual=medico_id, fecha_actual=fecha)

# ---------------------------------------------------------------------------
# Crear cita
# ---------------------------------------------------------------------------

@citas_bp.route('/nueva', methods=['GET', 'POST'])
@login_required
def nueva():
    if not puede_gestionar():
        abort(403)

    cur = mysql.connection.cursor()
    
    if request.method == 'POST':
        paciente_id = request.form['paciente_id']
        medico_id = request.form['medico_id']
        especialidad_id = request.form['especialidad_id']
        fecha_hora = request.form['fecha_hora']
        motivo = request.form['motivo'].strip()
        
        cur.execute(
            """INSERT INTO citas (paciente_id, medico_id, especialidad_id, fecha_hora, motivo, created_by)
               VALUES (%s, %s, %s, %s, %s, %s)""",
            (paciente_id, medico_id, especialidad_id, fecha_hora, motivo, session['user_id'])
        )
        mysql.connection.commit()
        nueva_id = cur.lastrowid
        
        log_accion(session['user_id'], 'CREATE_CITA', 'citas', nueva_id,
                   f"Cita creada para paciente ID: {paciente_id}", request.remote_addr)
        flash('Cita creada correctamente.', 'success')
        cur.close()
        return redirect(url_for('citas.lista'))

    cur.execute("SELECT id, nombre, apellidos, dni FROM pacientes ORDER BY apellidos")
    pacientes = cur.fetchall()
    medicos = get_all_medicos()
    especialidades = get_all_especialidades()
    cur.close()

    return render_template('citas/form.html', cita=None, pacientes=pacientes, 
                           medicos=medicos, especialidades=especialidades, accion='Nueva')

# ---------------------------------------------------------------------------
# Editar cita
# ---------------------------------------------------------------------------

@citas_bp.route('/<int:cid>/editar', methods=['GET', 'POST'])
@login_required
def editar(cid):
    if not puede_gestionar():
        abort(403)

    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM citas WHERE id = %s", (cid,))
    cita = cur.fetchone()
    
    if not cita:
        cur.close()
        abort(404)

    if request.method == 'POST':
        paciente_id = request.form['paciente_id']
        medico_id = request.form['medico_id']
        especialidad_id = request.form['especialidad_id']
        fecha_hora = request.form['fecha_hora']
        motivo = request.form['motivo'].strip()
        estado = request.form['estado']
        notas = request.form.get('notas', '').strip()

        cur.execute(
            """UPDATE citas SET paciente_id=%s, medico_id=%s, especialidad_id=%s, 
               fecha_hora=%s, motivo=%s, estado=%s, notas=%s
               WHERE id=%s""",
            (paciente_id, medico_id, especialidad_id, fecha_hora, motivo, estado, notas, cid)
        )
        mysql.connection.commit()
        
        log_accion(session['user_id'], 'UPDATE_CITA', 'citas', cid,
                   f"Cita actualizada ID: {cid}", request.remote_addr)
        flash('Cita actualizada correctamente.', 'success')
        cur.close()
        return redirect(url_for('citas.lista'))

    cur.execute("SELECT id, nombre, apellidos, dni FROM pacientes ORDER BY apellidos")
    pacientes = cur.fetchall()
    medicos = get_all_medicos()
    especialidades = get_all_especialidades()
    cur.close()

    return render_template('citas/form.html', cita=cita, pacientes=pacientes, 
                           medicos=medicos, especialidades=especialidades, accion='Editar')

# ---------------------------------------------------------------------------
# Cancelar cita
# ---------------------------------------------------------------------------

@citas_bp.route('/<int:cid>/cancelar', methods=['POST'])
@login_required
def cancelar(cid):
    cur = mysql.connection.cursor()
    cur.execute("UPDATE citas SET estado='CANCELADA' WHERE id=%s", (cid,))
    mysql.connection.commit()
    
    log_accion(session['user_id'], 'CANCEL_CITA', 'citas', cid,
               f"Cita cancelada ID: {cid}", request.remote_addr)
    flash('Cita cancelada.', 'info')
    cur.close()
    return redirect(url_for('citas.lista'))

# ---------------------------------------------------------------------------
# Completar cita e ir a historial
# ---------------------------------------------------------------------------

@citas_bp.route('/<int:cid>/completar', methods=['POST'])
@login_required
def completar(cid):
    if session.get('user_rol') not in ('ADMIN', 'MEDICO'):
        abort(403)
        
    cur = mysql.connection.cursor()
    cur.execute("UPDATE citas SET estado='COMPLETADA' WHERE id=%s", (cid,))
    mysql.connection.commit()
    cur.close()
    
    log_accion(session['user_id'], 'COMPLETE_CITA', 'citas', cid,
               f"Cita marcada como completada ID: {cid}", request.remote_addr)
    
    return redirect(url_for('citas.historial', cid=cid))

# ---------------------------------------------------------------------------
# Historial de cita (crear/ver)
# ---------------------------------------------------------------------------

@citas_bp.route('/<int:cid>/historial', methods=['GET', 'POST'])
@login_required
def historial(cid):
    if session.get('user_rol') not in ('ADMIN', 'MEDICO'):
        abort(403)

    cur = mysql.connection.cursor()
    
    # Obtener info de la cita para el contexto
    cur.execute("""
        SELECT c.*, p.nombre AS pac_nombre, p.apellidos AS pac_apellidos
        FROM citas c
        JOIN pacientes p ON c.paciente_id = p.id
        WHERE c.id = %s
    """, (cid,))
    cita = cur.fetchone()
    
    if not cita:
        cur.close()
        abort(404)
        
    # Verificar si el medico de la cita es el logueado
    if session.get('user_rol') == 'MEDICO' and cita['medico_id'] != session['user_id']:
        cur.close()
        abort(403)

    # Verificar si ya existe historial para esta cita
    cur.execute("SELECT * FROM historial_clinico WHERE cita_id = %s", (cid,))
    historial_existente = cur.fetchone()

    if request.method == 'POST':
        diagnostico = request.form['diagnostico'].strip()
        tratamiento = request.form.get('tratamiento', '').strip()
        observaciones = request.form.get('observaciones', '').strip()
        fecha_actual = request.form.get('fecha')
        
        if historial_existente:
            # Update
            cur.execute("""
                UPDATE historial_clinico 
                SET diagnostico=%s, tratamiento=%s, observaciones=%s 
                WHERE id=%s
            """, (diagnostico, tratamiento, observaciones, historial_existente['id']))
            accion = 'UPDATE_HISTORIAL'
            hid = historial_existente['id']
        else:
            # Insert
            import datetime
            fecha_actual = datetime.date.today().strftime('%Y-%m-%d')
            cur.execute("""
                INSERT INTO historial_clinico (cita_id, paciente_id, medico_id, diagnostico, tratamiento, observaciones, fecha)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (cid, cita['paciente_id'], cita['medico_id'], diagnostico, tratamiento, observaciones, fecha_actual))
            accion = 'CREATE_HISTORIAL'
            hid = cur.lastrowid
            
        mysql.connection.commit()
        log_accion(session['user_id'], accion, 'historial_clinico', hid,
                   f"Historial {'actualizado' if historial_existente else 'creado'} para cita {cid}", request.remote_addr)
        flash('Registro de historial guardado correctamente.', 'success')
        cur.close()
        return redirect(url_for('pacientes.detalle', pid=cita['paciente_id']))

    cur.close()
    return render_template('citas/historial_form.html', cita=cita, historial=historial_existente)
