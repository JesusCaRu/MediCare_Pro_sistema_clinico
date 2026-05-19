# MediCare Pro — Documentación Técnica

<p align="center">
  <img src="imagenes/logoj.png" alt="MediCare Pro Logo" width="150" style="border-radius: 8px;">
</p>

> **Sistema de Gestión Clínica** · Versión 1.0  
> Plataforma web para la digitalización y centralización de clínicas médicas.

---

## Tabla de Contenidos

1. [Descripción General](#1-descripción-general)
2. [Arquitectura del Sistema](#2-arquitectura-del-sistema)
3. [Diseño de la Base de Datos](#3-diseño-de-la-base-de-datos)
4. [Autenticación y Control de Acceso](#4-autenticación-y-control-de-acceso)
5. [Módulos Funcionales (CRUD)](#5-módulos-funcionales-crud)
6. [Exportación de Datos](#6-exportación-de-datos)
7. [Sistema de Auditoría](#7-sistema-de-auditoría)
8. [Pruebas Realizadas](#8-pruebas-realizadas)
9. [Guía de Instalación](#9-guía-de-instalación)
10. [Vista Previa de la Interfaz](#10-vista-previa-de-la-interfaz)

---

## 1. Descripción General

### Contexto y Motivación

MediCare Pro nace de la necesidad de digitalizar y centralizar la gestión operativa de una clínica médica. Las clínicas modernas requieren sistemas fiables para administrar la información de pacientes, programar citas, mantener historiales clínicos y garantizar la trazabilidad de las acciones del personal, todo ello bajo un modelo de acceso basado en roles que preserve la confidencialidad de los datos.

### Objetivos del Sistema

- **Centralizar** la gestión de pacientes, citas e historiales clínicos en una única plataforma.
- **Segmentar el acceso** mediante un sistema de roles que garantice que cada usuario solo accede a la información que le corresponde.
- **Garantizar la trazabilidad** de todas las acciones relevantes mediante un log de auditoría.
- **Facilitar el reporting** a través de la exportación de datos en formatos estándar (TXT, JSON).

### Casos de Uso Principales

| # | Caso de Uso | Actores implicados |
|---|-------------|-------------------|
| 1 | Autenticación por rol | Todos |
| 2 | Gestión del registro de pacientes | Admin, Recepcionista |
| 3 | Programación y control de citas | Admin, Médico, Recepcionista |
| 4 | Registro de historial clínico | Admin, Médico |
| 5 | Administración de usuarios y especialidades | Admin |
| 6 | Auditoría y trazabilidad del sistema | Admin |
| 7 | Exportación de datos (TXT / JSON) | Admin |

---

## 2. Arquitectura del Sistema

### Stack Tecnológico

| Capa | Tecnología |
|------|-----------|
| Backend | Python 3.9+ · Flask |
| Base de datos | MySQL 8.0 |
| Autenticación | Flask-Session · werkzeug.security (bcrypt/scrypt) |
| Frontend | HTML5 · CSS3 · Jinja2 |
| Contenedores | Docker · Docker Compose v2 |

### Estructura del Proyecto

```
medicare_pro/
├── app/
│   ├── __init__.py          # Factory de la aplicación Flask
│   ├── config.py            # Configuración (DB, secret key, rutas)
│   ├── routes/              # Blueprints por módulo
│   │   ├── auth.py
│   │   ├── pacientes.py
│   │   ├── citas.py
│   │   ├── usuarios.py
│   │   └── admin.py
│   ├── static/
│   │   └── uploads/         # Fotos de perfil del personal
│   └── templates/           # Plantillas Jinja2
├── exports/                 # Ficheros exportados (TXT / JSON)
├── medicare_pro.sql         # Esquema + datos semilla
├── requirements.txt
├── run.py
├── Dockerfile
└── docker-compose.yml
```

### Actores del Sistema

```
┌─────────────────────────────────────────────────┐
│                  MediCare Pro                   │
│                                                 │
│  ┌──────────┐  ┌──────────┐  ┌──────────────┐  │
│  │  ADMIN   │  │  MÉDICO  │  │RECEPCIONISTA │  │
│  │          │  │          │  │              │  │
│  │ Acceso   │  │ Acceso   │  │ Acceso       │  │
│  │ total    │  │ clínico  │  │ operativo    │  │
│  └──────────┘  └──────────┘  └──────────────┘  │
└─────────────────────────────────────────────────┘
```

**Admin** — Control total del sistema: gestión de usuarios, especialidades, configuración y acceso al log de auditoría completo.

**Médico** — Perfil clínico. Visualiza únicamente sus propias citas y los pacientes vinculados a ellas. Es el único perfil (junto con el Admin) habilitado para completar citas y generar entradas en el historial clínico.

**Recepcionista** — Perfil operativo. Gestiona el alta y edición de pacientes, y programa o cancela citas. Sin permisos de eliminación ni acceso a datos clínicos.

---

## 3. Diseño de la Base de Datos

### Diagrama Entidad-Relación

![Diagrama Entidad Relación](imagenes/diagrama%20entidad-relacion.png)

### Esquema de Tablas

#### `roles`
Catálogo de perfiles del sistema.

| Campo | Tipo | Descripción |
|-------|------|-------------|
| `id` | INT PK | Identificador |
| `nombre` | VARCHAR | `ADMIN`, `MEDICO`, `RECEPCIONISTA` |

#### `usuarios`
Personal de la clínica con acceso al sistema.

| Campo | Tipo | Descripción |
|-------|------|-------------|
| `id` | INT PK | Identificador |
| `nombre` | VARCHAR | Nombre completo |
| `email` | VARCHAR UNIQUE | Credencial de acceso |
| `password_hash` | VARCHAR | Contraseña cifrada (bcrypt/scrypt) |
| `rol_id` | FK → roles | Perfil asignado |
| `activo` | BOOLEAN | Baja lógica sin borrado físico |
| `foto_perfil` | VARCHAR | Ruta al archivo de imagen |

#### `especialidades`
Catálogo de ramas médicas disponibles en la clínica.

| Campo | Tipo | Descripción |
|-------|------|-------------|
| `id` | INT PK | Identificador |
| `nombre` | VARCHAR | Nombre de la especialidad |

#### `medicos_especialidades`
Tabla intermedia N:M entre médicos y especialidades.

| Campo | Tipo | Descripción |
|-------|------|-------------|
| `usuario_id` | FK → usuarios | Médico |
| `especialidad_id` | FK → especialidades | Especialidad asociada |

#### `pacientes`
Datos demográficos y de contacto de las personas atendidas.

| Campo | Tipo | Descripción |
|-------|------|-------------|
| `id` | INT PK | Identificador |
| `dni` | VARCHAR UNIQUE | Documento de identidad (clave natural) |
| `nombre` | VARCHAR | Nombre completo |
| `fecha_nacimiento` | DATE | — |
| `telefono` | VARCHAR | — |
| `email` | VARCHAR | — |
| `created_by` | FK → usuarios | Usuario que registró al paciente |

#### `citas`
Agendamiento entre paciente, médico y especialidad.

| Campo | Tipo | Descripción |
|-------|------|-------------|
| `id` | INT PK | Identificador |
| `paciente_id` | FK → pacientes | — |
| `medico_id` | FK → usuarios | — |
| `especialidad_id` | FK → especialidades | — |
| `fecha_hora` | DATETIME | Fecha y hora de la cita |
| `motivo` | TEXT | Motivo de la consulta |
| `estado` | ENUM | `PENDIENTE`, `COMPLETADA`, `CANCELADA` |
| `created_by` | FK → usuarios | Usuario que creó la cita |

#### `historial_clinico`
Resultado médico de una cita completada.

| Campo | Tipo | Descripción |
|-------|------|-------------|
| `id` | INT PK | Identificador |
| `cita_id` | FK → citas UNIQUE | Relación 1:1 con la cita |
| `diagnostico` | TEXT | Obligatorio al completar la cita |
| `tratamiento` | TEXT | Opcional |
| `observaciones` | TEXT | Opcional |

#### `audit_log`
Registro de trazabilidad de todas las acciones relevantes.

| Campo | Tipo | Descripción |
|-------|------|-------------|
| `id` | INT PK | Identificador |
| `usuario_id` | FK → usuarios | Quién realizó la acción |
| `accion` | VARCHAR | `LOGIN`, `LOGOUT`, `CREATE`, `UPDATE`, `DELETE`, `CANCEL`, `COMPLETE` |
| `tabla_afectada` | VARCHAR | Entidad sobre la que actuó |
| `registro_id` | INT | ID del registro afectado |
| `detalle` | TEXT | Descripción legible del evento |
| `ip` | VARCHAR | IP de origen (`request.remote_addr`) |
| `created_at` | DATETIME | Timestamp automático |

### Justificación del Diseño

El esquema sigue la **Tercera Forma Normal (3FN)**, eliminando dependencias transitivas y redundancias. Las decisiones de diseño más relevantes son:

- **Tabla `medicos_especialidades`**: permite la relación N:M entre médicos y especialidades sin duplicar datos.
- **Campo `activo` en `usuarios`**: implementa baja lógica, conservando la integridad referencial de las FK y el historial de auditoría.
- **Relación 1:1 `historial_clinico ↔ citas`**: garantiza que cada cita completada tenga exactamente un registro clínico asociado, sin posibilidad de duplicados.
- **Campo `created_by`**: presente en las entidades principales para vincular cada registro con el usuario responsable de su creación.

---

## 4. Autenticación y Control de Acceso

### Flujo de Autenticación

```
Usuario                    Flask                      MySQL
  │                          │                           │
  │── POST /login ──────────>│                           │
  │   {email, password}      │── SELECT WHERE email ──>  │
  │                          │   AND activo = TRUE        │
  │                          │<─ {usuario_id, hash, rol} ─│
  │                          │                           │
  │                          │── check_password_hash()   │
  │                          │   (werkzeug.security)     │
  │                          │                           │
  │                          │── INSERT audit_log ─────> │
  │                          │   accion = 'LOGIN'        │
  │                          │                           │
  │<─ Redirect /dashboard ───│                           │
  │   (según rol)            │                           │
```

1. El cliente envía `email` y `password` por POST.
2. Se busca el usuario con ese email y `activo = TRUE`. Si no existe o está inactivo, se deniega el acceso.
3. Se verifica la contraseña usando `check_password_hash` de `werkzeug.security` contra el hash almacenado (bcrypt/scrypt).
4. Si la verificación es exitosa, se inicializa la sesión Flask con `id`, `nombre`, `email` y `rol`.
5. Se registra el evento `LOGIN` en `audit_log` con la IP del solicitante.
6. El usuario es redirigido a su panel correspondiente según el rol.

### Credenciales de Prueba

| Usuario | Email | Contraseña | Rol |
|---------|-------|-----------|-----|
| Admin Sistema | `admin@medicare.com` | `Admin1234` | ADMIN |
| Dr. Juan García | `medico@medicare.com` | `Medico1234` | MEDICO |
| María Recepción | `recep@medicare.com` | `Recep1234` | RECEPCIONISTA |

> ⚠️ Estas credenciales son exclusivamente para entornos de prueba. Deben cambiarse antes de un despliegue en producción.

### Matriz de Permisos

| Acción | ADMIN | MÉDICO | RECEPCIONISTA |
|--------|:-----:|:------:|:-------------:|
| Login / Logout | ✅ | ✅ | ✅ |
| Gestión de Usuarios | ✅ | ❌ | ❌ |
| Gestión de Especialidades | ✅ | ❌ | ❌ |
| Ver Log de Auditoría | ✅ | ❌ | ❌ |
| Ver Todos los Pacientes | ✅ | ⚠️ Solo los suyos | ✅ |
| Crear / Editar Paciente | ✅ | ❌ | ✅ |
| Eliminar Paciente | ✅ | ❌ | ❌ |
| Ver Todas las Citas | ✅ | ⚠️ Solo las suyas | ✅ |
| Crear Citas | ✅ | ❌ | ✅ |
| Cancelar Citas | ✅ | ❌ | ✅ |
| Completar Citas + Historial | ✅ | ✅ | ❌ |

> ⚠️ = Acceso parcial con restricción por rol.

### Mecanismo de Restricción por Rol

El acceso a rutas protegidas se controla mediante decoradores de Flask. Si un usuario intenta acceder a una ruta fuera de su nivel de permisos, el sistema devuelve un error **HTTP 403 Forbidden**.

En el caso del rol Médico, la restricción sobre pacientes no es solo de ruta: la consulta SQL que obtiene los registros realiza un JOIN entre `pacientes` y `citas` filtrando por `medico_id`, de modo que el médico únicamente puede ver los pacientes que tienen al menos una cita asignada a él.

---

## 5. Módulos Funcionales (CRUD)

### 5.1 Pacientes

**Rutas disponibles:**

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/pacientes/` | Listado de pacientes |
| GET | `/pacientes/<id>` | Detalle de un paciente |
| GET/POST | `/pacientes/nuevo` | Alta de nuevo paciente |
| GET/POST | `/pacientes/<id>/editar` | Edición de datos |
| POST | `/pacientes/<id>/eliminar` | Eliminación (solo Admin) |

**Validaciones:**
- El campo `DNI` es único a nivel de sistema. Antes de crear o editar un paciente, se valida contra la base de datos. Si ya existe, se muestra un mensaje de error tipo `flash` sin persistir el registro.
- Los campos obligatorios se validan tanto en frontend (atributo `required`) como en backend antes de ejecutar la query.

**Restricción de visibilidad por rol (Médico):**
```sql
SELECT p.*
FROM pacientes p
INNER JOIN citas c ON c.paciente_id = p.id
WHERE c.medico_id = :usuario_id
GROUP BY p.id;
```

### 5.2 Citas

**Estados del ciclo de vida de una cita:**

```
  [PENDIENTE] ──────────────────> [COMPLETADA]
       │                               (Médico / Admin + Historial)
       │
       └──────────────────────────> [CANCELADA]
                                    (Admin / Recepcionista)
```

**Flujo completo:**

1. **Creación** (Admin / Recepcionista): Se selecciona paciente, médico, especialidad, fecha/hora y motivo. La cita se crea en estado `PENDIENTE`.
2. **Edición / Cancelación**: Disponible mientras la cita esté `PENDIENTE`. Al cancelar, el estado cambia a `CANCELADA` y se registra en el log.
3. **Completar** (Médico / Admin): Cambia el estado a `COMPLETADA` y redirige automáticamente al formulario de historial clínico, donde el diagnóstico es obligatorio y el tratamiento/observaciones son opcionales.

**Rutas disponibles:**

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/citas/` | Listado con filtros y estados |
| GET/POST | `/citas/nueva` | Programar nueva cita |
| GET/POST | `/citas/<id>/editar` | Modificar cita pendiente |
| POST | `/citas/<id>/cancelar` | Cancelar cita |
| GET/POST | `/citas/<id>/completar` | Completar + historial clínico |

### 5.3 Usuarios

> Módulo exclusivo del rol **ADMIN**.

**Funcionalidades:**
- Creación de cuentas de personal (médicos, recepcionistas, otros admins).
- Edición de datos personales y asignación de especialidades a médicos.
- Activación / desactivación de cuentas (`activo = TRUE/FALSE`) como baja lógica.
- Eliminación real del registro si no viola integridad referencial (FK); en caso contrario, se aplica baja lógica.
- Subida de foto de perfil: el nombre del fichero se sanitiza mediante `secure_filename` de `werkzeug.utils` antes de guardarse en `app/static/uploads/`.

### 5.4 Historial Clínico

El historial clínico no es un módulo independiente sino el paso final del flujo de una cita. Al marcar una cita como `COMPLETADA`, se genera obligatoriamente un registro en `historial_clinico` vinculado a esa cita (relación 1:1).

| Campo | Obligatorio | Descripción |
|-------|:-----------:|-------------|
| Diagnóstico | ✅ | Resultado de la consulta |
| Tratamiento | ❌ | Plan terapéutico |
| Observaciones | ❌ | Notas adicionales del médico |

---

## 6. Exportación de Datos

El sistema permite exportar datos de pacientes y citas en dos formatos, usando `send_file(..., as_attachment=True)` de Flask para forzar la descarga en el navegador.

### Formato TXT

Se genera un fichero de texto plano iterando sobre los registros y componiendo manualmente la estructura con cabeceras, separadores y saltos de línea para facilitar la lectura humana.

```
=== LISTADO DE PACIENTES ===
Exportado: 2024-11-15 10:30:00
Total: 25 pacientes

---------------------------
ID: 1
Nombre: Juan Pérez
DNI: 12345678A
Teléfono: 600 123 456
Email: juan@email.com
...
```

### Formato JSON

Se extraen los registros como diccionarios Python. Se utiliza un `CustomJSONEncoder` que extiende el encoder por defecto de Flask para serializar correctamente los tipos `datetime` y `date` de MySQL al formato **ISO 8601**, garantizando compatibilidad con otros sistemas.

```json
{
  "exportado": "2024-11-15T10:30:00",
  "total": 25,
  "pacientes": [
    {
      "id": 1,
      "nombre": "Juan Pérez",
      "dni": "12345678A",
      "fecha_nacimiento": "1985-03-22",
      ...
    }
  ]
}
```

---

## 7. Sistema de Auditoría

### Eventos Registrados

El sistema intercepta y persiste en `audit_log` los siguientes eventos:

| Acción | Descripción |
|--------|-------------|
| `LOGIN` | Inicio de sesión exitoso |
| `LOGOUT` | Cierre de sesión |
| `CREATE` | Creación de cualquier entidad principal |
| `UPDATE` | Modificación de un registro |
| `DELETE` | Eliminación de un registro |
| `CANCEL` | Cancelación de una cita |
| `COMPLETE` | Marcado de cita como completada |

### Datos Almacenados por Evento

```
usuario_id    → Quién realizó la acción
accion        → Tipo de evento (ver tabla anterior)
tabla_afectada→ Entidad afectada (pacientes, citas, usuarios…)
registro_id   → ID del registro sobre el que se actuó
detalle       → Descripción legible: "Paciente Juan Pérez creado"
ip            → Dirección IP de origen (request.remote_addr)
created_at    → Timestamp automático del servidor
```

### Acceso a los Logs

Los administradores disponen de dos vistas para consultar el log:

- **Widget en el Dashboard**: muestra los últimos eventos de forma resumida.
- **Vista dedicada** (`/admin/logs`): listado paginado con todos los eventos, filtrable por tipo de acción, tabla afectada y rango de fechas.

---

## 8. Pruebas Realizadas

### Autenticación

| Prueba | Resultado |
|--------|-----------|
| Login con credenciales correctas | ✅ Acceso concedido y sesión iniciada |
| Login con contraseña incorrecta | ✅ Acceso denegado, mensaje de error flash |
| Login con email no registrado | ✅ Acceso denegado, mensaje de error flash |
| Login con cuenta inactiva | ✅ Acceso denegado |
| Redirección al panel según rol | ✅ Correcto para Admin, Médico y Recepcionista |

### Control de Acceso (Roles)

| Prueba | Resultado |
|--------|-----------|
| Médico intenta acceder a `/admin/dashboard` | ✅ HTTP 403 Forbidden |
| Médico intenta ver detalle de paciente ajeno | ✅ HTTP 403 Forbidden |
| Recepcionista intenta eliminar un paciente | ✅ HTTP 403 Forbidden |
| Acceso a ruta protegida sin sesión activa | ✅ Redirección a `/login` |

### CRUD y Validaciones

| Prueba | Resultado |
|--------|-----------|
| Creación de paciente con DNI ya existente | ✅ Error flash, sin inserción |
| Alta de paciente con todos los campos válidos | ✅ Registro creado correctamente |
| Edición de cita en estado PENDIENTE | ✅ Actualización correcta |
| Completar cita sin diagnóstico | ✅ Formulario bloqueado, campo obligatorio |
| Subida de foto de perfil | ✅ Fichero sanitizado y guardado en `/static/uploads/` |

### Exportación

| Prueba | Resultado |
|--------|-----------|
| Exportar pacientes en TXT | ✅ Descarga correcta con formato legible |
| Exportar citas en JSON | ✅ Descarga correcta, fechas en ISO 8601 |

---

## 9. Guía de Instalación

El proyecto puede ejecutarse de dos formas: **en local** (Python + MySQL en tu máquina) o **con Docker** (sin instalar dependencias manualmente).

---

### Opción A — Instalación Local

**Requisitos previos:**
- Python 3.9 o superior
- MySQL Server instalado y en ejecución

#### Paso 1 — Preparar la base de datos

```bash
mysql -u root -p < medicare_pro.sql
```

> El archivo `medicare_pro.sql` incluye la creación de la base de datos desde cero (con DROP previo), todas las tablas y los datos semilla con contraseñas ya hasheadas.

#### Paso 2 — Crear entorno virtual e instalar dependencias

```bash
# Crear entorno virtual
python -m venv venv

# Activar entorno (Windows)
venv\Scripts\activate

# Activar entorno (macOS / Linux)
source venv/bin/activate

# Instalar dependencias
pip install -r requirements.txt
```

#### Paso 3 — Configurar la conexión a la base de datos

Edita `app/config.py` y ajusta los valores si difieren de tu entorno:

```python
MYSQL_HOST     = "localhost"
MYSQL_USER     = "root"
MYSQL_PASSWORD = "tu_contraseña"
MYSQL_DB       = "medicare_pro"
```

#### Paso 4 — Ejecutar la aplicación

```bash
python run.py
```

Abre el navegador en `http://localhost:5000`.

---

### Opción B — Instalación con Docker

Esta opción no requiere instalar Python ni MySQL en el equipo host. Docker Compose levanta automáticamente el contenedor de la aplicación Flask y una instancia de MySQL 8.0. El esquema y los datos semilla se cargan desde `medicare_pro.sql` en el primer arranque.

**Requisitos previos:**
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (o Docker Engine + Docker Compose v2) instalado y en ejecución.
- El directorio del proyecto debe contener: `Dockerfile`, `docker-compose.yml` y `medicare_pro.sql`.

#### Paso 1 — Construir y arrancar los contenedores

```bash
docker compose up --build
```

> La primera ejecución puede tardar unos minutos (descarga de imágenes base, build de la app e inicialización de MySQL). Cuando el servicio `app` indique que está escuchando, accede a `http://localhost:5000`.

#### Paso 2 — Usar la aplicación

Utiliza las [credenciales de prueba](#credenciales-de-prueba) para acceder. Por ejemplo: `admin@medicare.com` / `Admin1234`.

#### Variables de Entorno

Las siguientes variables están predefinidas en `docker-compose.yml`. Solo modifícalas si necesitas apuntar a otro entorno:

| Variable | Valor por defecto | Descripción |
|----------|------------------|-------------|
| `MYSQL_HOST` | `db` | Nombre del servicio MySQL en Docker |
| `MYSQL_USER` | `root` | Usuario de la base de datos |
| `MYSQL_PASSWORD` | `rootpassword` | Contraseña del usuario |
| `MYSQL_DB` | `medicare_pro` | Nombre de la base de datos |
| `SECRET_KEY` | `(definida en compose)` | Clave de cifrado de sesiones Flask |

#### Puertos Expuestos

| Servicio | Puerto | Acceso |
|----------|--------|--------|
| Aplicación Flask | `5000` | `http://localhost:5000` |
| MySQL | `3306` | Clientes externos (usuario: `root`, pass: `rootpassword`) |

#### Comandos de Gestión

| Acción | Comando |
|--------|---------|
| Arrancar en segundo plano | `docker compose up -d --build` |
| Ver logs en tiempo real | `docker compose logs -f` |
| Parar los contenedores | `docker compose down` |
| Parar y borrar la BD (reinicio limpio) | `docker compose down -v` |

> **Nota sobre volúmenes:** Los directorios `app/static/uploads/` (fotos de perfil) y `exports/` (ficheros exportados) se montan como volúmenes en tu disco local, por lo que persisten aunque reinicies o reconstruyas los contenedores.

---

## 10. Vista Previa de la Interfaz

Las capturas corresponden al perfil **Administrador**. Los perfiles de Médico y Recepcionista comparten el mismo diseño visual, con menús y acciones limitados según su rol.

### Inicio de Sesión
Pantalla de acceso con email y contraseña. Tras autenticarse, el sistema redirige al usuario a su panel según el rol asignado.

![Inicio de Sesión](imagenes/login.png)

### Dashboard (Administrador)
Panel de control con indicadores clave y accesos rápidos a los módulos principales.

![Dashboard del administrador](imagenes/dashboard%20admin.png)

### Gestión de Pacientes
Listado completo del registro de pacientes con opciones de búsqueda, alta, edición y eliminación.

![Gestión de pacientes](imagenes/Pacientes%20admin.png)

### Gestión de Citas
Agenda médica con filtros por estado (`PENDIENTE`, `COMPLETADA`, `CANCELADA`) y acciones disponibles según el rol.

![Gestión de citas](imagenes/citas%20admin.png)

### Gestión de Usuarios
Administración de cuentas del personal: creación, edición, foto de perfil y activación/desactivación.

![Gestión de usuarios](imagenes/usuarios.png)

### Log de Auditoría
Registro paginado de la actividad del sistema para trazabilidad y seguridad.

![Log de auditoría](imagenes/logs.png)

---

*Documentación generada para MediCare Pro v1.0*