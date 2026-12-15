# Sistema de gestión escolar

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

La app usa el procedimiento `sp_generar_codigo` y `sp_validar_codigo` para los usuarios de rol `usuario`. Como aún no hay envío por correo, `OTP_LOCAL_TEST=true` muestra el código solo para pruebas locales; déjalo en `false` en cualquier despliegue público. El envío seguro por correo debe configurarse antes de habilitar usuarios normales en producción.

## Variables de entorno

| Variable | Valor predeterminado |
| --- | --- |
| `DB_HOST` | `127.0.0.1` |
| `DB_PORT` | `3306` |
| `DB_USER` | `root` |
| `DB_PASSWORD` | Sin valor; configúralo en `.env` |
| `DB_NAME` | `escuela` |
| `FLASK_SECRET_KEY` | Se genera una clave temporal si no se configura |
| `OTP_LOCAL_TEST` | `false` |

No publiques credenciales, archivos `.env`, fotos de empleados ni reportes con datos personales.
