# 🏥 MediCare Pro — Sistema de Gestión de Clínica Médica
### Proyecto Flask + MySQL | RA 3.3 · 3.4 · 3.5

> **INSTRUCCIONES PARA EL AGENTE DE IA**: Este README es una especificación completa. Debes construir TODOS los archivos descritos aquí, exactamente con la estructura, rutas, nombres y lógica indicados. No omitas ninguna sección. Sigue el orden de construcción indicado al final.

---

## 📋 Descripción del Proyecto

Aplicación web de gestión para una clínica médica, desarrollada con **Python + Flask** y base de datos **MySQL**. Simula un sistema real de producción con autenticación, roles, CRUD completo, exportación de ficheros y auditoría.

**Tema elegido**: Clínica Médica — *MediCare Pro*

Entidades principales:
- Usuarios del sistema (médicos, recepcionistas, admin)
- Pacientes
- Citas médicas
- Historiales clínicos
- Especialidades médicas

---

## 🗂️ Estructura de Archivos a Generar

```
medicare_pro/
│
├── app/
│   ├── __init__.py
│   ├── config.py
│   ├── models.py
│   ├── auth/
│   │   ├── __init__.py
│   │   └── routes.py
│   ├── admin/
│   │   ├── __init__.py
│   │   └── routes.py
│   ├── pacientes/
│   │   ├── __init__.py
│   │   └── routes.py
│   ├── citas/
│   │   ├── __init__.py
│   │   └── routes.py
│   ├── exportar/
│   │   ├── __init__.py
│   │   └── routes.py
│   ├── static/
│   │   ├── css/
│   │   │   └── style.css
│   │   ├── js/
│   │   │   └── main.js
│   │   └── uploads/
│   │       └── .gitkeep
│   └── templates/
│       ├── base.html
│       ├── auth/
│       │   └── login.html
│       ├── admin/
│       │   ├── dashboard.html
│       │   ├── usuarios.html
│       │   ├── usuario_form.html
│       │   └── logs.html
│       ├── pacientes/
│       │   ├── lista.html
│       │   ├── detalle.html
│       │   └── form.html
│       └── citas/
│           ├── lista.html
│           └── form.html
│
├── exports/
│   └── .gitkeep
├── run.py
├── requirements.txt
├── medicare_pro.sql
└── DOCUMENTACION.md
```

---

## 🗄️ BASE DE DATOS — Especificación SQL Completa

**Archivo**: `medicare_pro.sql`

Crea la base de datos con el siguiente esquema **exacto**. El archivo SQL debe incluir: DROP IF EXISTS, CREATE DATABASE, USE, todas las tablas con PK/FK, e INSERT de datos de prueba.

### Tablas requeridas:

#### 1. `roles`
```sql
CREATE TABLE roles (
  id INT AUTO_INCREMENT PRIMARY KEY,
  nombre VARCHAR(50) NOT NULL UNIQUE,         -- 'ADMIN', 'MEDICO', 'RECEPCIONISTA'
  descripcion TEXT,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

#### 2. `usuarios`
```sql
CREATE TABLE usuarios (
  id INT AUTO_INCREMENT PRIMARY KEY,
  nombre VARCHAR(100) NOT NULL,
  apellidos VARCHAR(100) NOT NULL,
  email VARCHAR(150) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,        -- bcrypt hash
  rol_id INT NOT NULL,
  activo BOOLEAN DEFAULT TRUE,
  foto VARCHAR(255) DEFAULT NULL,             -- nombre del fichero subido
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  FOREIGN KEY (rol_id) REFERENCES roles(id)
);
```

#### 3. `especialidades`
```sql
CREATE TABLE especialidades (
  id INT AUTO_INCREMENT PRIMARY KEY,
  nombre VARCHAR(100) NOT NULL UNIQUE,
  descripcion TEXT,
  activa BOOLEAN DEFAULT TRUE
);
```

#### 4. `medicos_especialidades` ← tabla intermedia
```sql
CREATE TABLE medicos_especialidades (
  usuario_id INT NOT NULL,
  especialidad_id INT NOT NULL,
  PRIMARY KEY (usuario_id, especialidad_id),
  FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE CASCADE,
  FOREIGN KEY (especialidad_id) REFERENCES especialidades(id) ON DELETE CASCADE
);
```

#### 5. `pacientes`
```sql
CREATE TABLE pacientes (
  id INT AUTO_INCREMENT PRIMARY KEY,
  nombre VARCHAR(100) NOT NULL,
  apellidos VARCHAR(100) NOT NULL,
  dni VARCHAR(20) NOT NULL UNIQUE,
  fecha_nacimiento DATE NOT NULL,
  telefono VARCHAR(20),
  email VARCHAR(150),
  direccion TEXT,
  alergias TEXT DEFAULT NULL,
  created_by INT,                             -- usuario que lo registró
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  FOREIGN KEY (created_by) REFERENCES usuarios(id)
);
```

#### 6. `citas`
```sql
CREATE TABLE citas (
  id INT AUTO_INCREMENT PRIMARY KEY,
  paciente_id INT NOT NULL,
  medico_id INT NOT NULL,
  especialidad_id INT NOT NULL,
  fecha_hora DATETIME NOT NULL,
  motivo TEXT NOT NULL,
  estado ENUM('PENDIENTE','CONFIRMADA','COMPLETADA','CANCELADA') DEFAULT 'PENDIENTE',
  notas TEXT DEFAULT NULL,
  created_by INT,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  FOREIGN KEY (paciente_id) REFERENCES pacientes(id),
  FOREIGN KEY (medico_id) REFERENCES usuarios(id),
  FOREIGN KEY (especialidad_id) REFERENCES especialidades(id),
  FOREIGN KEY (created_by) REFERENCES usuarios(id)
);
```

#### 7. `historial_clinico`
```sql
CREATE TABLE historial_clinico (
  id INT AUTO_INCREMENT PRIMARY KEY,
  cita_id INT NOT NULL,
  paciente_id INT NOT NULL,
  medico_id INT NOT NULL,
  diagnostico TEXT NOT NULL,
  tratamiento TEXT,
  observaciones TEXT,
  fecha DATE NOT NULL,
  FOREIGN KEY (cita_id) REFERENCES citas(id),
  FOREIGN KEY (paciente_id) REFERENCES pacientes(id),
  FOREIGN KEY (medico_id) REFERENCES usuarios(id)
);
```

#### 8. `audit_log` (mejora opcional)
```sql
CREATE TABLE audit_log (
  id INT AUTO_INCREMENT PRIMARY KEY,
  usuario_id INT,
  accion VARCHAR(100) NOT NULL,               -- 'CREATE_PACIENTE', 'DELETE_CITA', etc.
  tabla_afectada VARCHAR(50),
  registro_id INT,
  detalle TEXT,
  ip VARCHAR(45),
  timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE SET NULL
);
```

### Datos de prueba (INSERT):

```sql
-- Roles
INSERT INTO roles (nombre, descripcion) VALUES
  ('ADMIN', 'Administrador con acceso total'),
  ('MEDICO', 'Médico con acceso a sus pacientes y citas'),
  ('RECEPCIONISTA', 'Gestión de citas y pacientes');

-- Usuarios (contraseñas en bcrypt, contraseña real indicada en comentario)
-- admin@medicare.com → password: Admin1234
-- medico@medicare.com → password: Medico1234
-- recep@medicare.com → password: Recep1234
-- Genera los hashes con: from werkzeug.security import generate_password_hash

INSERT INTO especialidades (nombre, descripcion) VALUES
  ('Cardiología', 'Enfermedades del corazón'),
  ('Pediatría', 'Atención médica infantil'),
  ('Traumatología', 'Lesiones y huesos'),
  ('Dermatología', 'Enfermedades de la piel'),
  ('Medicina General', 'Atención primaria');

-- Al menos 3 pacientes con datos coherentes
-- Al menos 5 citas con distintos estados
-- Al menos 3 historiales clínicos
-- Al menos 3 registros en audit_log
```

> **INSTRUCCIÓN AL AGENTE**: Genera los hashes bcrypt reales en el SQL usando Python antes de insertarlos, o bien usa un script auxiliar `seed.py` que haga los INSERT con `generate_password_hash`.

---

## ⚙️ CONFIGURACIÓN — `app/config.py`

```python
import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'medicare_secret_key_2024_dev')
    MYSQL_HOST = os.environ.get('MYSQL_HOST', 'localhost')
    MYSQL_USER = os.environ.get('MYSQL_USER', 'root')
    MYSQL_PASSWORD = os.environ.get('MYSQL_PASSWORD', '')
    MYSQL_DB = os.environ.get('MYSQL_DB', 'medicare_pro')
    MYSQL_CURSORCLASS = 'DictCursor'
    UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'uploads')
    MAX_CONTENT_LENGTH = 2 * 1024 * 1024  # 2MB máximo
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
    EXPORT_FOLDER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'exports')
```

---

## 🏗️ INICIALIZACIÓN — `app/__init__.py`

```python
from flask import Flask
from flask_mysqldb import MySQL
from .config import Config
import os

mysql = MySQL()

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    mysql.init_app(app)

    # Crear carpetas si no existen
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(app.config['EXPORT_FOLDER'], exist_ok=True)

    # Registrar blueprints
    from .auth.routes import auth_bp
    from .admin.routes import admin_bp
    from .pacientes.routes import pacientes_bp
    from .citas.routes import citas_bp
    from .exportar.routes import exportar_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(pacientes_bp, url_prefix='/pacientes')
    app.register_blueprint(citas_bp, url_prefix='/citas')
    app.register_blueprint(exportar_bp, url_prefix='/exportar')

    return app
```

---

## 🔐 AUTENTICACIÓN — `app/auth/routes.py`

Implementa las siguientes rutas en el blueprint `auth_bp`:

### `GET /` y `GET /login`
- Redirige a dashboard si ya hay sesión activa
- Muestra formulario de login

### `POST /login`
- Lee `email` y `password` del formulario
- Busca usuario en BD por email donde `activo = TRUE`
- Verifica contraseña con `check_password_hash`
- Si válido: guarda en `session`: `user_id`, `user_nombre`, `user_email`, `user_rol`, `user_rol_id`
- Registra en `audit_log`: acción `'LOGIN'`
- Redirige según rol: ADMIN → `/admin/dashboard`, otros → `/pacientes/`
- Si inválido: flash error, redirige a login

### `GET /logout`
- Limpia session
- Registra `'LOGOUT'` en audit_log
- Redirige a login

### Decoradores de protección (en `app/auth/routes.py` o archivo utils):

```python
from functools import wraps
from flask import session, redirect, url_for, flash, abort

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Debes iniciar sesión', 'warning')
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
```

---

## 👑 MÓDULO ADMIN — `app/admin/routes.py`

Blueprint: `admin_bp`, prefijo: `/admin`
**Todas las rutas requieren `@admin_required`**

### Rutas a implementar:

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/admin/dashboard` | Stats: total usuarios, pacientes, citas hoy, citas pendientes |
| GET | `/admin/usuarios` | Lista todos los usuarios con su rol |
| GET | `/admin/usuarios/nuevo` | Formulario crear usuario |
| POST | `/admin/usuarios/nuevo` | Crea usuario (hash password con bcrypt) |
| GET | `/admin/usuarios/<id>/editar` | Formulario editar usuario |
| POST | `/admin/usuarios/<id>/editar` | Actualiza usuario (si password vacío, no cambia) |
| POST | `/admin/usuarios/<id>/eliminar` | Elimina usuario (no puede eliminarse a sí mismo) |
| GET | `/admin/logs` | Lista audit_log con paginación (20 por página) |
| GET | `/admin/especialidades` | CRUD de especialidades |
| POST | `/admin/especialidades/nuevo` | Crear especialidad |
| POST | `/admin/especialidades/<id>/editar` | Editar especialidad |
| POST | `/admin/especialidades/<id>/eliminar` | Eliminar si no tiene citas |

**Lógica de subida de foto de perfil**:
- Campo `foto` en formulario de usuario (input file)
- Valida extensión con `allowed_extensions()`
- Guarda con nombre seguro: `secure_filename()` + uuid4
- Guarda ruta relativa en BD
- Si no se sube foto, mantiene la anterior

**Registra en audit_log** cada CREATE, UPDATE, DELETE.

---

## 🏥 MÓDULO PACIENTES — `app/pacientes/routes.py`

Blueprint: `pacientes_bp`, prefijo: `/pacientes`
**Todas las rutas requieren `@login_required`**

### Rutas:

| Método | Ruta | ADMIN | MEDICO | RECEPCIONISTA |
|--------|------|-------|--------|---------------|
| GET | `/pacientes/` | Todos | Sus pacientes (citas suyas) | Todos |
| GET | `/pacientes/<id>` | ✅ | ✅ (solo sus pacientes) | ✅ |
| GET/POST | `/pacientes/nuevo` | ✅ | ❌ (403) | ✅ |
| GET/POST | `/pacientes/<id>/editar` | ✅ | ❌ | ✅ |
| POST | `/pacientes/<id>/eliminar` | ✅ | ❌ | ❌ |

**Reglas de negocio**:
- MEDICO solo ve pacientes que tienen citas asignadas a él
- RECEPCIONISTA puede crear y editar, no eliminar
- Al crear paciente, `created_by` = `session['user_id']`
- Validar que DNI sea único antes de insertar
- La vista detalle muestra el historial clínico del paciente

---

## 📅 MÓDULO CITAS — `app/citas/routes.py`

Blueprint: `citas_bp`, prefijo: `/citas`
**Todas las rutas requieren `@login_required`**

### Rutas:

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/citas/` | Lista citas (ADMIN/RECEP: todas; MEDICO: las suyas) |
| GET/POST | `/citas/nueva` | Crear cita (ADMIN y RECEPCIONISTA) |
| GET/POST | `/citas/<id>/editar` | Editar cita |
| POST | `/citas/<id>/cancelar` | Cambiar estado a CANCELADA |
| POST | `/citas/<id>/completar` | Cambiar a COMPLETADA + crear historial |
| GET/POST | `/citas/<id>/historial` | Ver/crear registro de historial clínico |

**Lógica especial `completar`**:
- Cambia estado de cita a COMPLETADA
- Redirige a formulario de historial clínico
- El formulario pide: diagnóstico, tratamiento, observaciones
- Inserta en `historial_clinico`

---

## 📤 MÓDULO EXPORTAR — `app/exportar/routes.py`

Blueprint: `exportar_bp`, prefijo: `/exportar`
**Requiere `@login_required`**

### Rutas:

#### `GET /exportar/pacientes/txt`
- Exporta todos los pacientes (o los del médico si rol MEDICO)
- Formato TXT:
```
=== LISTADO DE PACIENTES - MediCare Pro ===
Fecha de exportación: 2024-01-15 10:30:00
Total de registros: 3
============================================

[1] GARCÍA LÓPEZ, María
    DNI: 12345678A
    Fecha de nacimiento: 1985-03-22
    Teléfono: 666-123-456
    Email: maria@email.com
    Alergias: Penicilina
    Registrado el: 2024-01-10

[2] ...
```
- Guarda archivo en `exports/pacientes_YYYYMMDD_HHMMSS.txt`
- Retorna como descarga con `send_file()`, `as_attachment=True`

#### `GET /exportar/pacientes/json`
- Mismo conjunto de datos en JSON
- Estructura:
```json
{
  "exportado_en": "2024-01-15T10:30:00",
  "exportado_por": "admin@medicare.com",
  "total": 3,
  "pacientes": [
    {
      "id": 1,
      "nombre": "María",
      "apellidos": "García López",
      "dni": "12345678A",
      "fecha_nacimiento": "1985-03-22",
      "telefono": "666-123-456",
      "email": "maria@email.com",
      "alergias": "Penicilina"
    }
  ]
}
```
- Guarda en `exports/pacientes_YYYYMMDD_HHMMSS.json`
- Retorna como descarga

#### `GET /exportar/citas/txt`
- Exporta citas del sistema (filtradas por rol)
- Formato similar al de pacientes, incluyendo: fecha, paciente, médico, estado, motivo

#### `GET /exportar/citas/json`
- Mismo contenido en JSON

---

## 🎨 TEMPLATES HTML

### `templates/base.html`
- Navbar con: logo "MediCare Pro", menú de navegación
- Menú según rol:
  - ADMIN: Dashboard Admin | Pacientes | Citas | Usuarios | Logs | Exportar
  - MEDICO: Mis Pacientes | Mis Citas | Exportar
  - RECEPCIONISTA: Pacientes | Citas | Exportar
- Footer con nombre del usuario logado y rol
- Flash messages estilizados
- Bootstrap 5 desde CDN
- Icono de usuario con foto de perfil en navbar

### `templates/auth/login.html`
- Formulario centrado con logo
- Campos: email, password
- Botón "Iniciar Sesión"
- Mensajes de error con flash
- Diseño limpio tipo panel médico (colores: azul/blanco)

### `templates/admin/dashboard.html`
- 4 tarjetas de estadísticas: Total Usuarios, Total Pacientes, Citas Hoy, Pendientes
- Tabla de últimas 5 citas
- Tabla de últimas 5 acciones en audit_log

### `templates/admin/usuarios.html`
- Tabla con: ID, Nombre, Email, Rol, Estado (badge), Foto, Acciones
- Botones: Editar, Eliminar (con confirmación JS)
- Botón "Nuevo Usuario"

### `templates/admin/usuario_form.html`
- Campos: nombre, apellidos, email, password (opcional en edición), rol (select), activo (checkbox), foto (file)
- Preview de foto si existe

### `templates/pacientes/lista.html`
- Buscador por nombre/DNI (filtro en JavaScript sobre la tabla)
- Tabla: Nombre, DNI, Teléfono, Email, Acciones
- Botones según rol

### `templates/pacientes/detalle.html`
- Datos completos del paciente
- Sección "Historial Clínico" con tabla de visitas
- Sección "Próximas Citas"
- Botones de acción según rol

### `templates/pacientes/form.html`
- Campos: nombre, apellidos, dni, fecha_nacimiento, telefono, email, direccion, alergias

### `templates/citas/lista.html`
- Filtros: estado, médico, fecha (formulario GET)
- Tabla: Fecha/Hora, Paciente, Médico, Especialidad, Estado (badge de color), Acciones

### `templates/citas/form.html`
- Select de paciente (buscar/filtrar)
- Select de médico (solo usuarios con rol MEDICO)
- Select de especialidad
- Datetime local para fecha/hora
- Textarea para motivo
- Select de estado (en edición)

---

## 📦 DEPENDENCIAS — `requirements.txt`

```
Flask==3.0.0
Flask-MySQLdb==1.0.1
Werkzeug==3.0.1
mysqlclient==2.2.0
```

---

## 🚀 PUNTO DE ENTRADA — `run.py`

```python
from app import create_app

app = create_app()

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
```

---

## 📝 MODELOS HELPER — `app/models.py`

No uses ORM. Usa funciones helper que ejecuten SQL directo con `flask_mysqldb`. Implementa al menos:

```python
from app import mysql

def get_db():
    """Retorna cursor DictCursor"""
    ...

def log_accion(usuario_id, accion, tabla=None, registro_id=None, detalle=None, ip=None):
    """Inserta registro en audit_log"""
    ...

def get_usuario_by_id(user_id):
    """Retorna dict del usuario o None"""
    ...

def get_paciente_by_id(paciente_id):
    ...

def get_citas_by_medico(medico_id):
    ...
```

---

## 🔒 SEGURIDAD OBLIGATORIA

Implementa estas medidas **en Flask, no solo en HTML**:

1. **Verificación de rol en cada ruta** con decoradores, no confiar en el template
2. **CSRF básico**: verifica que POST vengan del mismo origen (o usa Flask-WTF si se prefiere)
3. **Sanitización**: nunca formatear SQL con f-strings; usar siempre `%s` con parámetros
4. **Sesión segura**: `SECRET_KEY` robusto, `session.permanent = False`
5. **Control de acceso a recursos**: un MEDICO no puede ver `/pacientes/<id>` de un paciente que no es suyo → retorna 403

---

## 📊 DOCUMENTACIÓN — `DOCUMENTACION.md`

Genera este archivo con las siguientes secciones:

```markdown
# Documentación Técnica — MediCare Pro

## 1. Análisis del Sistema
- Descripción del problema
- Actores del sistema (Admin, Médico, Recepcionista)
- Casos de uso principales

## 2. Diseño de la Base de Datos
- Diagrama entidad-relación (en texto/ASCII)
- Descripción de cada tabla
- Justificación de las relaciones
- Descripción de claves foráneas y cardinalidades

## 3. Sistema de Login y Roles
- Flujo de autenticación paso a paso
- Tabla de usuarios del sistema con credenciales de prueba
- Tabla de permisos por rol
- Implementación de bcrypt

## 4. CRUD — Descripción por Módulo
- Pacientes: rutas, validaciones, restricciones por rol
- Citas: flujo completo desde creación hasta historial
- Usuarios: gestión administrativa
- Especialidades: mantenimiento

## 5. Exportación de Ficheros
- Formato TXT: estructura y ejemplo
- Formato JSON: estructura y ejemplo
- Implementación técnica con send_file()

## 6. Auditoría (Mejora Opcional)
- Qué acciones se registran
- Estructura de audit_log
- Vista de logs en panel admin

## 7. Pruebas Realizadas
- Prueba de login correcto/incorrecto
- Prueba de acceso denegado (403)
- Prueba de CRUD completo
- Prueba de exportación
- Errores encontrados y solución

## 8. Instrucciones de Instalación
- Requisitos previos
- Pasos de instalación
- Configuración de base de datos
- Ejecución
```

---

## 🛠️ INSTRUCCIONES DE INSTALACIÓN (para el README final)

```bash
# 1. Clonar/descomprimir el proyecto
cd medicare_pro

# 2. Crear entorno virtual
python -m venv venv
source venv/bin/activate        # Linux/Mac
venv\Scripts\activate           # Windows

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Crear la base de datos en MySQL
mysql -u root -p < medicare_pro.sql

# 5. (Opcional) Ajustar credenciales en app/config.py

# 6. Ejecutar la aplicación
python run.py
```

**Credenciales de prueba:**

| Usuario | Email | Contraseña | Rol |
|---------|-------|-----------|-----|
| Admin Sistema | admin@medicare.com | Admin1234 | ADMIN |
| Dr. García | medico@medicare.com | Medico1234 | MEDICO |
| Recepción | recep@medicare.com | Recep1234 | RECEPCIONISTA |

**URL de acceso**: `http://localhost:5000`

---

## 📋 ORDEN DE CONSTRUCCIÓN PARA EL AGENTE DE IA

Sigue este orden exacto:

1. **`requirements.txt`** — dependencias
2. **`medicare_pro.sql`** — base de datos completa con datos de prueba y hashes reales
3. **`run.py`** — punto de entrada
4. **`app/config.py`** — configuración
5. **`app/__init__.py`** — factory y extensiones
6. **`app/models.py`** — helpers de BD
7. **`app/auth/__init__.py`** y **`app/auth/routes.py`** — login/logout/decoradores
8. **`app/admin/__init__.py`** y **`app/admin/routes.py`** — panel admin
9. **`app/pacientes/__init__.py`** y **`app/pacientes/routes.py`**
10. **`app/citas/__init__.py`** y **`app/citas/routes.py`**
11. **`app/exportar/__init__.py`** y **`app/exportar/routes.py`**
12. **`app/static/css/style.css`** — estilos personalizados sobre Bootstrap 5
13. **`app/static/js/main.js`** — confirmaciones de borrado, filtro de tabla, preview foto
14. **`app/templates/base.html`** — layout base con navbar y flash
15. **Todos los templates** en el orden de los módulos
16. **`DOCUMENTACION.md`** — documentación técnica completa

---

## ✅ CHECKLIST DE VERIFICACIÓN FINAL

Antes de entregar, verifica:

- [ ] `medicare_pro.sql` ejecuta sin errores en MySQL limpio
- [ ] Login funciona con las 3 cuentas de prueba
- [ ] ADMIN puede hacer CRUD de usuarios
- [ ] MEDICO no puede acceder a `/admin/*` (retorna 403)
- [ ] RECEPCIONISTA no puede eliminar pacientes (retorna 403)
- [ ] Exportación TXT descarga archivo correctamente
- [ ] Exportación JSON descarga archivo correctamente
- [ ] Audit log registra: login, logout, crear paciente, editar paciente, crear cita, cancelar cita
- [ ] Subida de foto de usuario funciona
- [ ] Contraseñas guardadas como hash bcrypt (nunca en texto plano)
- [ ] No hay SQL injection posible (uso de parámetros `%s`)
- [ ] ZIP final contiene: carpeta del proyecto + `medicare_pro.sql` + `DOCUMENTACION.md`

---

*Proyecto para módulo de Bases de Datos — RA 3.3 · 3.4 · 3.5*
*Tema: Sistema de Gestión de Clínica Médica — MediCare Pro*