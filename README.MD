# Documentación Técnica — MediCare Pro

## Vista previa de la interfaz

Capturas de pantalla de MediCare Pro para ver el aspecto visual de la aplicación. Las pantallas de gestión corresponden al perfil **Administrador**; médicos y recepcionistas comparten el mismo diseño, con menús y acciones limitados según su rol.

### Inicio de sesión

Pantalla de acceso con email y contraseña. Tras autenticarse, el usuario es redirigido a su panel según el rol.

![Pantalla de inicio de sesión](imagenes/login.png)

### Dashboard (administrador)

Resumen con indicadores y accesos rápidos al panel de control.

![Dashboard del administrador](imagenes/dashboard%20admin.png)

### Pacientes

Listado y gestión del registro de pacientes de la clínica.

![Gestión de pacientes](imagenes/Pacientes%20admin.png)

### Citas

Agenda y control de citas médicas (estados, filtros y acciones).

![Gestión de citas](imagenes/citas%20admin.png)

### Usuarios

Administración de cuentas del personal (médicos, recepcionistas, etc.).

![Gestión de usuarios](imagenes/usuarios.png)

### Auditoría (logs)

Registro de actividad del sistema para trazabilidad y seguridad.

![Log de auditoría](imagenes/logs.png)

---

## 1. Análisis del Sistema

### Descripción del problema

El sistema MediCare Pro nace de la necesidad de digitalizar y centralizar la gestión de una clínica médica. Las clínicas modernas requieren sistemas fiables para manejar la información de pacientes, el agendamiento de citas, y los historiales clínicos de manera segura y eficiente, garantizando que el personal acceda únicamente a la información que le corresponde.

### Actores del sistema

- **Admin**: Tiene acceso total al sistema. Es el encargado de gestionar (crear, editar, eliminar) las cuentas de los usuarios (médicos y recepcionistas), acceder al log de auditoría del sistema para revisar la actividad, y gestionar las especialidades y otras tablas maestras.
- **Médico**: Es el usuario principal del sistema desde el punto de vista clínico. Solo tiene acceso a los datos de los pacientes que tienen citas programadas con él, y puede visualizar y gestionar únicamente sus propias citas. Es el único perfil (junto con el admin en casos excepcionales) que debe poder completar citas añadiendo el registro al historial clínico.
- **Recepcionista**: Encargado de la atención al público. Puede crear y editar pacientes y agendar o cancelar citas médicas, asignando pacientes a los médicos correspondientes. Por seguridad, no tiene permisos para eliminar pacientes o registros.

### Casos de uso principales

- Autenticación de usuarios según su rol.
- Gestión de la base de pacientes (Alta, Modificación, Visualización).
- Programación y control de citas médicas.
- Registro de historiales clínicos vinculados a citas completadas.
- Auditoría de las acciones realizadas en el sistema (trazabilidad).
- Exportación de datos de citas y pacientes en formatos TXT y JSON para reporting.

## 2. Diseño de la Base de Datos

### Diagrama entidad-relación

```text
+----------------+       +-------------------------+       +-------------------+
|     roles      |       |  medicos_especialidades |       |  especialidades   |
+----------------+       +-------------------------+       +-------------------+
| id (PK)        |1     N| usuario_id (PK, FK)     |N     1| id (PK)           |
| nombre         |<------| especialidad_id (PK, FK)|------>| nombre            |
| descripcion    |       +-------------------------+       | descripcion       |
+----------------+                                         | activa            |
                                                           +-------------------+
                                                                     ^
                                                                     | 1
+----------------+                                         +-------------------+
|   usuarios     |1                                       N|       citas       |
+----------------+---------------------------------------->+-------------------+
| id (PK)        |                                         | id (PK)           |
| rol_id (FK)    |1                                       N| paciente_id (FK)  |
| nombre         |---------------------------------------->| medico_id (FK)    |
| apellidos      |                                         | especialidad_id(FK)
| email          |1                                       N| fecha_hora        |
| password_hash  |--------------+                          | motivo            |
| activo         |              |                          | estado            |
| foto           |              |                          | created_by (FK)   |
+----------------+              v                          +-------------------+
                               +-------------------+                 | 1
                               |    audit_log      |                 |
+----------------+             +-------------------+                 |
|   pacientes    |1           N| id (PK)           |                 v N
+----------------+------------>| usuario_id (FK)   |       +-------------------+
| id (PK)        |             | accion            |      N| historial_clinico |
| dni            |             | tabla_afectada    |   +-->+-------------------+
| nombre         |             | registro_id       |   |   | id (PK)           |
| apellidos      |             | detalle           |   |   | cita_id (FK)      |
| telefono       |             | ip                |   |   | paciente_id (FK)  |
| email          |             | timestamp         |   |   | medico_id (FK)    |
| direccion      |             +-------------------+   |   | diagnostico       |
| alergias       |                                     |   | tratamiento       |
| created_by (FK)|1                                   N|   | observaciones     |
+----------------+-------------------------------------+   | fecha             |
                                                           +-------------------+
```

### Descripción de cada tabla

- **roles**: Almacena los perfiles del sistema (ADMIN, MEDICO, RECEPCIONISTA).
- **usuarios**: Personal de la clínica que accede al sistema. Las contraseñas se almacenan cifradas.
- **especialidades**: Catálogo de ramas de la medicina.
- **medicos_especialidades**: Relaciona qué médicos atienden qué especialidades (N:M).
- **pacientes**: Datos demográficos y de contacto de las personas atendidas.
- **citas**: Registro de agendamiento entre un paciente y un médico para una especialidad en un momento concreto.
- **historial_clinico**: Datos médicos resultantes de una cita completada.
- **audit_log**: Tabla de trazabilidad que registra las acciones importantes (LOGIN, CREATE, UPDATE, DELETE) para auditoría de seguridad.

### Justificación de las relaciones

Se ha utilizado un esquema relacional normalizado (3FN) para evitar duplicidad de datos y mantener la integridad referencial. El uso de la tabla intermedia `medicos_especialidades` permite que un médico atienda múltiples especialidades. Todas las entidades principales guardan una relación con el usuario que las creó (created_by) o un log de auditoría para fines de trazabilidad.

## 3. Sistema de Login y Roles

### Flujo de autenticación

1. El usuario envía sus credenciales (email y password) mediante POST.
2. Se busca en la base de datos el registro que coincida con el email y tenga el campo `activo = TRUE`.
3. Si el usuario existe, se utiliza la función `check_password_hash` de `werkzeug.security` para comparar la contraseña plana introducida con el hash bcrypt / scrypt almacenado.
4. Si coincide, se inicializa la sesión en Flask guardando la ID, nombre, email y rol del usuario, y se registra un evento `LOGIN` en el `audit_log`.
5. El sistema redirige al usuario a su panel correspondiente basándose en su rol.

### Credenciales de prueba


| Usuario         | Email                                             | Contraseña | Rol           |
| --------------- | ------------------------------------------------- | ---------- | ------------- |
| Admin Sistema   | [admin@medicare.com](mailto:admin@medicare.com)   | Admin1234  | ADMIN         |
| Dr. Juan García | [medico@medicare.com](mailto:medico@medicare.com) | Medico1234 | MEDICO        |
| María Recepción | [recep@medicare.com](mailto:recep@medicare.com)   | Recep1234  | RECEPCIONISTA |


### Tabla de permisos


| Acción                 | ADMIN | MEDICO         | RECEPCIONISTA |
| ---------------------- | ----- | -------------- | ------------- |
| Login / Logout         | ✅     | ✅              | ✅             |
| Gestión Usuarios       | ✅     | ❌              | ❌             |
| Gestión Especialidades | ✅     | ❌              | ❌             |
| Ver Logs Auditoría     | ✅     | ❌              | ❌             |
| Ver Todos Pacientes    | ✅     | ❌ (Solo suyos) | ✅             |
| Crear/Editar Paciente  | ✅     | ❌              | ✅             |
| Eliminar Paciente      | ✅     | ❌              | ❌             |
| Ver Todas Citas        | ✅     | ❌ (Solo suyas) | ✅             |
| Crear Citas            | ✅     | ❌              | ✅             |
| Cancelar Citas         | ✅     | ❌              | ✅             |
| Completar Citas        | ✅     | ✅              | ❌             |


## 4. CRUD — Descripción por Módulo

### Pacientes

- **Rutas**: `/pacientes/`, `/pacientes/<id>`, `/pacientes/nuevo`, `/pacientes/<id>/editar`, `/pacientes/<id>/eliminar`.
- **Validaciones**: Se requiere que el DNI sea único en todo el sistema. Si se intenta crear o editar un paciente introduciendo un DNI ya existente, la base de datos es validada previamente y se muestra un mensaje de error tipo flash.
- **Restricciones**: Los médicos tienen una query específica que cruza la tabla de citas con la de pacientes para que solo puedan visualizar a los pacientes que tienen al menos una cita asignada a ellos.

### Citas

- **Flujo Completo**: El proceso comienza con la creación de la cita por parte del ADMIN o RECEPCIONISTA, seleccionando paciente, médico, especialidad, fecha y motivo. La cita nace en estado `PENDIENTE`. Desde la lista, se puede editar o cancelar. El Médico (o Admin) tiene la opción de marcar la cita como `COMPLETADA`, lo cual cambia el estado y redirige al formulario de historial clínico donde debe introducir el diagnóstico, y opcionalmente el tratamiento y observaciones.

### Usuarios

- Solo accesible por ADMIN. Permite la creación, modificación, desactivación y eliminación (lógica mediante `activo` o borrado real si no viola FK) de cuentas de personal de la clínica. Incluye subida de foto de perfil con sanitización de nombre mediante `secure_filename`.

## 5. Exportación de Ficheros

- **Implementación técnica**: Se utiliza la función `send_file(..., as_attachment=True)` de Flask.
- **Formato TXT**: Se genera un fichero de texto plano iterando sobre los datos, añadiendo cabeceras, saltos de línea e indentaciones para facilitar la lectura humana de listados de pacientes y citas.
- **Formato JSON**: Se extraen los datos como diccionarios, y se utiliza `json.dump` junto a un codificador personalizado (`CustomJSONEncoder`) para transformar correctamente los objetos `datetime` o `date` de MySQL a formato ISO 8601 en el documento final.

## 6. Auditoría

- **Qué se registra**: El sistema intercepta y guarda en la tabla `audit_log` cada vez que ocurre un LOGIN, LOGOUT, CREATE, UPDATE, DELETE, CANCEL o COMPLETE.
- **Estructura**: Almacena el `usuario_id` que ejecutó la acción, el nombre de la `accion`, la `tabla_afectada`, el `registro_id` si aplica, una descripción de `detalle` legible, la `ip` desde la que se solicitó (`request.remote_addr`) y el timestamp.
- **Vista**: Existe un panel en el Dashboard y en una vista dedicada paginada (`/admin/logs`) que permite a los administradores trazar los eventos de seguridad del sistema.

## 7. Pruebas Realizadas

- **Autenticación**: Validación exitosa del ingreso con contraseñas correctas. Validación de denegación de acceso y mensajes de error con contraseñas o emails inválidos. Redirección correcta basada en rol tras el login.
- **Control de Acceso (403)**: Se ha intentado acceder a `/admin/dashboard` estando logueado como Médico, resultando exitosamente en un error 403. Igualmente, un médico no puede ver detalles (`/pacientes/X`) de pacientes que no sean suyos.
- **CRUD**: Pruebas completas de creación, lectura, actualización y eliminación. La validación del DNI funciona y lanza advertencias al detectar duplicados. La subida de imagen de perfil de usuarios renombra el fichero y lo guarda en la carpeta estática adecuadamente.
- **Exportación**: Ambos formatos (TXT y JSON) descargan correctamente archivos con los nombres correspondientes.

## 8. Instrucciones de Instalación

Puedes ejecutar el proyecto **en local** (Python + MySQL en tu máquina) o **con Docker** (sin instalar Python ni MySQL manualmente).

### Opción A — Instalación local

1. **Requisitos**: Python 3.9 o superior, MySQL Server instalado y ejecutándose.
2. **Preparar BD**:
  - Ejecutar en MySQL: `mysql -u root -p < medicare_pro.sql`
  - El archivo SQL ya incluye un DROP de la base de datos anterior, crea las tablas y genera los datos semilla de prueba junto con las contraseñas reales hashadas.
3. **Entorno y Dependencias**:
  - `python -m venv venv`
  - `venv\Scripts\activate` (En Windows)
  - `pip install -r requirements.txt`
4. **Configuración**:
  - En `app/config.py`, ajustar `MYSQL_USER`, `MYSQL_PASSWORD`, y `MYSQL_HOST` si difieren de las credenciales de tu sistema local.
5. **Ejecución**:
  - `python run.py`
  - Acceder a `http://localhost:5000` en el navegador web.

### Opción B — Instalación con Docker

No necesitas instalar Python ni MySQL en tu equipo. Docker levanta la aplicación Flask y una base MySQL 8.0; el esquema y los datos de prueba se cargan solos desde `medicare_pro.sql` la primera vez que arranca el contenedor de la base de datos.

1. **Requisitos**: [Docker Desktop](https://www.docker.com/products/docker-desktop/) (o Docker Engine + Docker Compose v2) instalado y en ejecución.
2. **Clonar o abrir el proyecto** en una carpeta que contenga `Dockerfile`, `docker-compose.yml` y `medicare_pro.sql`.
3. **Construir y arrancar** (desde la raíz del proyecto):
  ```bash
    docker compose up --build
  ```
    La primera ejecución puede tardar unos minutos (descarga de imágenes, build de la app e inicialización de MySQL). Cuando veas que el servicio `app` está escuchando, abre el navegador en `http://localhost:5000`.
4. **Credenciales de prueba**: Usa las mismas que en la sección [Credenciales de prueba](#credenciales-de-prueba) (por ejemplo `admin@medicare.com` / `Admin1234`).
5. **Variables de entorno** (opcional): En `docker-compose.yml` ya están definidas `MYSQL_HOST`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_DB` y `SECRET_KEY` para el contenedor. Solo modifícalas si necesitas otro entorno.
6. **Comandos útiles**:

  | Acción                                 | Comando                        |
  | -------------------------------------- | ------------------------------ |
  | Arrancar en segundo plano              | `docker compose up -d --build` |
  | Ver logs                               | `docker compose logs -f`       |
  | Parar contenedores                     | `docker compose down`          |
  | Parar y borrar la BD (reinicio limpio) | `docker compose down -v`       |

    Los volúmenes montados conservan las fotos de perfil (`app/static/uploads`) y las exportaciones (`exports`) en tu disco aunque reinicies los contenedores.
7. **Puertos**: La aplicación queda en el puerto **5000**; MySQL queda expuesto en **3306** por si quieres conectarte con un cliente externo (usuario `root`, contraseña `rootpassword`, base `medicare_pro`).

