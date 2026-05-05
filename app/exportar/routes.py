import os
import json
from datetime import datetime
from flask import Blueprint, session, send_file, current_app, abort
from app import mysql
from app.auth.routes import login_required

exportar_bp = Blueprint('exportar', __name__)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def get_pacientes_data():
    cur = mysql.connection.cursor()
    if session.get('user_rol') == 'MEDICO':
        cur.execute("""
            SELECT DISTINCT p.* 
            FROM pacientes p
            JOIN citas c ON c.paciente_id = p.id
            WHERE c.medico_id = %s
            ORDER BY p.apellidos, p.nombre
        """, (session['user_id'],))
    else:
        cur.execute("SELECT * FROM pacientes ORDER BY apellidos, nombre")
    pacientes = cur.fetchall()
    cur.close()
    return pacientes

def get_citas_data():
    cur = mysql.connection.cursor()
    query = """
        SELECT c.id, c.fecha_hora, c.motivo, c.estado, 
               p.nombre AS pac_nombre, p.apellidos AS pac_apellidos, p.dni,
               u.nombre AS med_nombre, u.apellidos AS med_apellidos,
               e.nombre AS especialidad
        FROM citas c
        JOIN pacientes p ON c.paciente_id = p.id
        JOIN usuarios u ON c.medico_id = u.id
        JOIN especialidades e ON c.especialidad_id = e.id
    """
    if session.get('user_rol') == 'MEDICO':
        query += " WHERE c.medico_id = %s ORDER BY c.fecha_hora DESC"
        cur.execute(query, (session['user_id'],))
    else:
        query += " ORDER BY c.fecha_hora DESC"
        cur.execute(query)
    citas = cur.fetchall()
    cur.close()
    return citas

# Custom JSON encoder para manejar dates y datetimes de MySQL
class CustomJSONEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        if hasattr(obj, 'isoformat'):
            return obj.isoformat()
        return super().default(obj)

# ---------------------------------------------------------------------------
# Exportar Pacientes
# ---------------------------------------------------------------------------

@exportar_bp.route('/pacientes/txt')
@login_required
def pacientes_txt():
    pacientes = get_pacientes_data()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    filename_base = f"pacientes_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
    filepath = os.path.join(current_app.config['EXPORT_FOLDER'], filename_base)
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write("=== LISTADO DE PACIENTES - MediCare Pro ===\n")
        f.write(f"Fecha de exportación: {now_str}\n")
        f.write(f"Total de registros: {len(pacientes)}\n")
        f.write("============================================\n\n")
        
        for i, p in enumerate(pacientes, 1):
            f.write(f"[{i}] {p['apellidos'].upper()}, {p['nombre']}\n")
            f.write(f"    DNI: {p['dni']}\n")
            f.write(f"    Fecha de nacimiento: {p['fecha_nacimiento']}\n")
            f.write(f"    Teléfono: {p.get('telefono', 'N/A')}\n")
            f.write(f"    Email: {p.get('email', 'N/A')}\n")
            f.write(f"    Alergias: {p.get('alergias') or 'Ninguna'}\n")
            f.write(f"    Registrado el: {p['created_at'].strftime('%Y-%m-%d') if p.get('created_at') else 'N/A'}\n\n")

    return send_file(filepath, as_attachment=True)


@exportar_bp.route('/pacientes/json')
@login_required
def pacientes_json():
    pacientes = get_pacientes_data()
    filename_base = f"pacientes_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    filepath = os.path.join(current_app.config['EXPORT_FOLDER'], filename_base)
    
    data = {
        "exportado_en": datetime.now().isoformat(),
        "exportado_por": session.get('user_email'),
        "total": len(pacientes),
        "pacientes": pacientes
    }
    
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2, cls=CustomJSONEncoder)
        
    return send_file(filepath, as_attachment=True)

# ---------------------------------------------------------------------------
# Exportar Citas
# ---------------------------------------------------------------------------

@exportar_bp.route('/citas/txt')
@login_required
def citas_txt():
    citas = get_citas_data()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    filename_base = f"citas_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
    filepath = os.path.join(current_app.config['EXPORT_FOLDER'], filename_base)
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write("=== LISTADO DE CITAS - MediCare Pro ===\n")
        f.write(f"Fecha de exportación: {now_str}\n")
        f.write(f"Total de registros: {len(citas)}\n")
        f.write("========================================\n\n")
        
        for i, c in enumerate(citas, 1):
            f.write(f"[{i}] Cita #{c['id']} - {c['estado']}\n")
            f.write(f"    Fecha/Hora: {c['fecha_hora']}\n")
            f.write(f"    Paciente: {c['pac_nombre']} {c['pac_apellidos']} ({c['dni']})\n")
            f.write(f"    Médico: Dr/a. {c['med_nombre']} {c['med_apellidos']}\n")
            f.write(f"    Especialidad: {c['especialidad']}\n")
            f.write(f"    Motivo: {c['motivo']}\n\n")

    return send_file(filepath, as_attachment=True)


@exportar_bp.route('/citas/json')
@login_required
def citas_json():
    citas = get_citas_data()
    filename_base = f"citas_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    filepath = os.path.join(current_app.config['EXPORT_FOLDER'], filename_base)
    
    data = {
        "exportado_en": datetime.now().isoformat(),
        "exportado_por": session.get('user_email'),
        "total": len(citas),
        "citas": citas
    }
    
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2, cls=CustomJSONEncoder)
        
    return send_file(filepath, as_attachment=True)
