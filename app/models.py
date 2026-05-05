from app import mysql


# ---------------------------------------------------------------------------
# Helpers de base de datos
# ---------------------------------------------------------------------------

def get_db():
    """Retorna cursor DictCursor."""
    return mysql.connection.cursor()


def log_accion(usuario_id, accion, tabla=None, registro_id=None, detalle=None, ip=None):
    """Inserta un registro en audit_log."""
    cur = get_db()
    cur.execute(
        """INSERT INTO audit_log (usuario_id, accion, tabla_afectada, registro_id, detalle, ip)
           VALUES (%s, %s, %s, %s, %s, %s)""",
        (usuario_id, accion, tabla, registro_id, detalle, ip)
    )
    mysql.connection.commit()
    cur.close()


def get_usuario_by_id(user_id):
    """Retorna dict del usuario o None."""
    cur = get_db()
    cur.execute(
        "SELECT u.*, r.nombre AS rol_nombre FROM usuarios u JOIN roles r ON u.rol_id = r.id WHERE u.id = %s",
        (user_id,)
    )
    user = cur.fetchone()
    cur.close()
    return user


def get_paciente_by_id(paciente_id):
    """Retorna dict del paciente o None."""
    cur = get_db()
    cur.execute("SELECT * FROM pacientes WHERE id = %s", (paciente_id,))
    paciente = cur.fetchone()
    cur.close()
    return paciente


def get_citas_by_medico(medico_id):
    """Retorna lista de citas asignadas al médico."""
    cur = get_db()
    cur.execute(
        """SELECT c.*, p.nombre AS pac_nombre, p.apellidos AS pac_apellidos,
                  e.nombre AS especialidad_nombre
           FROM citas c
           JOIN pacientes p ON c.paciente_id = p.id
           JOIN especialidades e ON c.especialidad_id = e.id
           WHERE c.medico_id = %s
           ORDER BY c.fecha_hora DESC""",
        (medico_id,)
    )
    citas = cur.fetchall()
    cur.close()
    return citas


def get_all_roles():
    cur = get_db()
    cur.execute("SELECT * FROM roles ORDER BY id")
    roles = cur.fetchall()
    cur.close()
    return roles


def get_all_especialidades():
    cur = get_db()
    cur.execute("SELECT * FROM especialidades ORDER BY nombre")
    esp = cur.fetchall()
    cur.close()
    return esp


def get_all_medicos():
    cur = get_db()
    cur.execute(
        "SELECT u.* FROM usuarios u JOIN roles r ON u.rol_id = r.id WHERE r.nombre = 'MEDICO' AND u.activo = TRUE"
    )
    medicos = cur.fetchall()
    cur.close()
    return medicos
