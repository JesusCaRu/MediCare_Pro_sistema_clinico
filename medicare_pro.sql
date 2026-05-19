-- ============================================================
-- MediCare Pro — Base de datos completa
-- ============================================================

SET NAMES utf8mb4;

DROP DATABASE IF EXISTS medicare_pro;
CREATE DATABASE medicare_pro CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE medicare_pro;

-- ------------------------------------------------------------
-- 1. roles
-- ------------------------------------------------------------
CREATE TABLE roles (
  id INT AUTO_INCREMENT PRIMARY KEY,
  nombre VARCHAR(50) NOT NULL UNIQUE,
  descripcion TEXT,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ------------------------------------------------------------
-- 2. usuarios
-- ------------------------------------------------------------
CREATE TABLE usuarios (
  id INT AUTO_INCREMENT PRIMARY KEY,
  nombre VARCHAR(100) NOT NULL,
  apellidos VARCHAR(100) NOT NULL,
  email VARCHAR(150) NOT NULL UNIQUE,
  password_hash VARCHAR(512) NOT NULL,
  rol_id INT NOT NULL,
  activo BOOLEAN DEFAULT TRUE,
  foto VARCHAR(255) DEFAULT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  FOREIGN KEY (rol_id) REFERENCES roles(id)
);

-- ------------------------------------------------------------
-- 3. especialidades
-- ------------------------------------------------------------
CREATE TABLE especialidades (
  id INT AUTO_INCREMENT PRIMARY KEY,
  nombre VARCHAR(100) NOT NULL UNIQUE,
  descripcion TEXT,
  activa BOOLEAN DEFAULT TRUE
);

-- ------------------------------------------------------------
-- 4. medicos_especialidades (tabla intermedia)
-- ------------------------------------------------------------
CREATE TABLE medicos_especialidades (
  usuario_id INT NOT NULL,
  especialidad_id INT NOT NULL,
  PRIMARY KEY (usuario_id, especialidad_id),
  FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE CASCADE,
  FOREIGN KEY (especialidad_id) REFERENCES especialidades(id) ON DELETE CASCADE
);

-- ------------------------------------------------------------
-- 5. pacientes
-- ------------------------------------------------------------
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
  created_by INT,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  FOREIGN KEY (created_by) REFERENCES usuarios(id)
);

-- ------------------------------------------------------------
-- 6. citas
-- ------------------------------------------------------------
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

-- ------------------------------------------------------------
-- 7. historial_clinico
-- ------------------------------------------------------------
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

-- ------------------------------------------------------------
-- 8. audit_log
-- ------------------------------------------------------------
CREATE TABLE audit_log (
  id INT AUTO_INCREMENT PRIMARY KEY,
  usuario_id INT,
  accion VARCHAR(100) NOT NULL,
  tabla_afectada VARCHAR(50),
  registro_id INT,
  detalle TEXT,
  ip VARCHAR(45),
  timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE SET NULL
);

-- ============================================================
-- DATOS DE PRUEBA
-- ============================================================

-- Roles
INSERT INTO roles (nombre, descripcion) VALUES
  ('ADMIN',         'Administrador con acceso total'),
  ('MEDICO',        'Médico con acceso a sus pacientes y citas'),
  ('RECEPCIONISTA', 'Gestión de citas y pacientes');

-- Usuarios
-- admin@medicare.com     → Admin1234
-- medico@medicare.com    → Medico1234
-- recep@medicare.com     → Recep1234
INSERT INTO usuarios (nombre, apellidos, email, password_hash, rol_id, activo) VALUES
  ('Admin',    'Sistema',   'admin@medicare.com',  'scrypt:32768:8:1$GcnV5pnSNOxd14Z2$3457bb20a2f73a50d0e9d88dd4aa7ab5760c1afa20e780d1bd31328adfa1e5ed478f5fa44191c61a37facf1fc907d8f896977038db82fe8b02c5aab12866197a', 1, TRUE),
  ('Dr. Juan', 'García',    'medico@medicare.com', 'scrypt:32768:8:1$pS3OTdfNynPrAFlP$9e134d3fe64389137543bdff1a1ae838dc3eb681e06345a083293834cea80ff225e3aa4020775e93f378c89e848b16e6bf6acf32f5a2480c072359ef5dd347df', 2, TRUE),
  ('María',    'Recepción', 'recep@medicare.com',  'scrypt:32768:8:1$5DsLgcCPnY3MLg5m$f8b18fee72afd2d2a67d7ee6c320ac729eae7ea82b42ad697ea948440e37b7081fe344534640548ea62d3e7e9876be8331d4430c8d12ca16d23fc29692d7f22f', 3, TRUE);

-- Especialidades
INSERT INTO especialidades (nombre, descripcion) VALUES
  ('Cardiología',     'Enfermedades del corazón'),
  ('Pediatría',       'Atención médica infantil'),
  ('Traumatología',   'Lesiones y huesos'),
  ('Dermatología',    'Enfermedades de la piel'),
  ('Medicina General','Atención primaria');

-- Médico → especialidades
INSERT INTO medicos_especialidades (usuario_id, especialidad_id) VALUES
  (2, 1),
  (2, 5);

-- Pacientes
INSERT INTO pacientes (nombre, apellidos, dni, fecha_nacimiento, telefono, email, direccion, alergias, created_by) VALUES
  ('María',   'García López',  '12345678A', '1985-03-22', '666-123-456', 'maria@email.com',   'Calle Mayor 1, Madrid',     'Penicilina',        3),
  ('Carlos',  'Martínez Ruiz', '87654321B', '1972-07-14', '677-234-567', 'carlos@email.com',  'Av. Libertad 22, Valencia', 'Ninguna',           3),
  ('Laura',   'Sánchez Díaz',  '11223344C', '1990-11-05', '688-345-678', 'laura@email.com',   'Paseo Goya 15, Zaragoza',   'Aspirina, Ibuprofeno', 1);

-- Citas
INSERT INTO citas (paciente_id, medico_id, especialidad_id, fecha_hora, motivo, estado, notas, created_by) VALUES
  (1, 2, 1, '2024-05-10 09:00:00', 'Control tensión arterial',    'COMPLETADA', 'Primera revisión anual',       3),
  (2, 2, 5, '2024-05-12 10:30:00', 'Dolor de cabeza recurrente',  'CONFIRMADA', NULL,                           3),
  (3, 2, 1, '2024-05-15 11:00:00', 'Revisión post-operatoria',    'PENDIENTE',  NULL,                           1),
  (1, 2, 5, '2024-05-20 08:30:00', 'Seguimiento medicación',      'PENDIENTE',  NULL,                           3),
  (2, 2, 5, '2024-04-28 09:45:00', 'Revisión anual completa',     'CANCELADA',  'Paciente no acudió a la cita', 3);

-- Historial clínico
INSERT INTO historial_clinico (cita_id, paciente_id, medico_id, diagnostico, tratamiento, observaciones, fecha) VALUES
  (1, 1, 2, 'Hipertensión arterial leve', 'Enalapril 5mg/día', 'Reducir sal y ejercicio moderado', '2024-05-10'),
  (2, 2, 2, 'Cefalea tensional',          'Paracetamol 1g/8h y reposo', 'Se recomienda hidratación adecuada', '2024-05-12'),
  (5, 2, 2, 'Revisión anual sin hallazgos relevantes', 'Sin tratamiento', 'Próxima revisión en 12 meses', '2024-04-28');

-- Audit log inicial
INSERT INTO audit_log (usuario_id, accion, tabla_afectada, registro_id, detalle, ip) VALUES
  (1, 'LOGIN',           'usuarios',  1, 'Inicio de sesión correcto', '127.0.0.1'),
  (3, 'CREATE_PACIENTE', 'pacientes', 1, 'Paciente María García creado', '127.0.0.1'),
  (3, 'CREATE_CITA',     'citas',     1, 'Cita creada para paciente 1', '127.0.0.1');
