# Sistema Web del Datacenter

Aplicación Flask conectada a MySQL en Google Cloud SQL. Usa las tablas `areas`, `usuarios`, `generar_codigo` y `registros`.

## Configuración

1. Crea y activa un entorno Python, y copia `.env.example` como `.env`:

   ```powershell
   py -m venv env
   Copy-Item .env.example .env
   ```

2. En `.env`, establece los datos de Cloud SQL en `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD` y `DB_NAME`; reemplaza `FLASK_SECRET_KEY` por una clave aleatoria larga. No subas `.env` a GitHub.
3. Instala las dependencias y ejecuta la aplicación desde la raíz del proyecto:

   ```powershell
   .\env\Scripts\python.exe -m pip install -r requirements.txt
   .\env\Scripts\python.exe .\my-app\run.py
   ```

4. Abre <http://127.0.0.1:5000/>.
5. Si todavía no hay una cuenta con rol `admin`, el enlace de configuración permite crear el primer administrador. Mantén la aplicación accesible solo desde tu equipo hasta completar ese paso.

## Base de datos

Antes de ejecutar por primera vez (y una sola vez por base), corre `migracion_datacenter.sql` en MySQL Workbench: agrega `areas.activo`, cambia el código temporal a 4 dígitos y crea las 4 áreas de ejemplo.

## Cómo funciona el acceso

1. El **administrador** crea áreas (activas/inactivas) y usuarios; cada usuario tiene **una sola área**.
2. En **Generar Código** el administrador genera para un usuario un código de **4 dígitos, válido 1 minuto y de un solo uso**.
3. El usuario inicia sesión con **correo + clave + código temporal**. El foquito del login está verde si ese correo puede entrar en este momento y rojo si no (sin código vigente, código vencido, área inactiva, etc.). Los administradores no necesitan código.
4. Al entrar, el usuario va directo a **su área** y no puede abrir ninguna otra. Una luz verde se mantiene 1 minuto y luego se apaga.
5. Tras 5 intentos fallidos en 5 minutos, la cuenta se bloquea temporalmente.

## Variables de entorno

| Variable | Valor predeterminado |
| --- | --- |
| `DB_HOST` | `127.0.0.1` |
| `DB_PORT` | `3306` |
| `DB_USER` | `root` |
| `DB_PASSWORD` | Sin valor; configúralo en `.env` |
| `DB_NAME` | `escuela` |
| `FLASK_SECRET_KEY` | Se genera una clave temporal si no se configura |

No publiques credenciales, archivos `.env`, fotos de empleados ni reportes con datos personales.
