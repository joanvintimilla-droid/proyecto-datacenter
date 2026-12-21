-- =====================================================================
-- Migración Datacenter: ejecutar UNA vez en la BD `escuela` (Workbench)
-- Primero en tu copia local; después, el mismo script en Cloud SQL.
-- =====================================================================
SET NAMES utf8mb4;
USE escuela;

-- 1) Estado activo/inactivo de cada área (1 = activa, 0 = inactiva)
ALTER TABLE areas
  ADD COLUMN activo TINYINT(1) NOT NULL DEFAULT 1 AFTER descripcion;

-- 2) El código temporal ahora es de 4 dígitos (antes 6).
--    Se borran los códigos viejos de 6 dígitos (ya no sirven).
DELETE FROM generar_codigo WHERE id_codigo > 0;  -- con WHERE por el modo seguro de Workbench
ALTER TABLE generar_codigo
  MODIFY COLUMN codigo CHAR(4) NOT NULL;

-- 3) Qué administrador generó cada código (para auditoría)
ALTER TABLE generar_codigo
  ADD COLUMN generado_por INT NULL AFTER id_usuario;

-- 4) Índice para buscar rápido el código vigente de un usuario
CREATE INDEX idx_codigo_vigente
  ON generar_codigo (id_usuario, usado, fecha_expiracion);

-- 5) Las 4 áreas de ejemplo (omite las que ya existan)
INSERT IGNORE INTO areas (nombre, descripcion, activo) VALUES
  ('Monitoreo',   'Temperatura y humedad de la sala', 1),
  ('Baterías',    'Banco de baterías y autonomía',    1),
  ('Servidores',  'Racks y servidores del datacenter', 1),
  ('Ventilación', 'Ventiladores y temperatura por zona', 1);
