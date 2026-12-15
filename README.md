## CRUD con Python 🐍 MySQL 💾 y un Dashboard Asombroso 🚀

##### Aprende a desarrollar un sistema CRUD utilizando Python 🐍 y MySQL 💾 mientras creas un impresionante panel de control. Este curso te guiará a través de la creación de aplicaciones interactivas y eficientes, permitiéndote gestionar datos con facilidad.

![](https://raw.githubusercontent.com/urian121/imagenes-proyectos-github/master/Dashboard-python-login-urian-viera.png)

![](https://raw.githubusercontent.com/urian121/imagenes-proyectos-github/master/dashboard-python-crear-user-urian-viera.png)

![](https://raw.githubusercontent.com/urian121/imagenes-proyectos-github/master/dashboard-python-recuperar-clave-urian-viera.png)

![](https://raw.githubusercontent.com/urian121/imagenes-proyectos-github/master/dashborad-python-home-urian-viera.png)

![](https://raw.githubusercontent.com/urian121/imagenes-proyectos-github/master/dashboard-python-registrar-cliente-urian-viera.png)

![](https://raw.githubusercontent.com/urian121/imagenes-proyectos-github/master/dashboard-python-lista-empleados-urian-viera.png)

![](https://raw.githubusercontent.com/urian121/imagenes-proyectos-github/master/dashboard-python-lista-usuarios-urian-viera.png)

![](https://raw.githubusercontent.com/urian121/imagenes-proyectos-github/master/dashboard-python-editar-perfil-urian-viera.png)

![](https://raw.githubusercontent.com/urian121/imagenes-proyectos-github/master/dashboard-python-reporte-empleados-urian-viera.png)

### Requerimientos 📋

    Servidor Web (Apache)
    MySQL 5 o superior
    phpMyAdmin (opcional)
    Puedes usar un todo en uno como XAMPP, WAMPP u otro.

### Instrucciones para descarga 🔧

    Descarga el proyecto
    Importa el archivo crud_python.sql a MySQL
    Cambia los datos de conexión en el archivo conexionBD.py
    Crea el entono virtual (opcional)  `virtualenv env`
    Activas tu entorno virtual . env/Scripts/activate`
    Ejecutas el archivo `pip install -r requirements.txt` para instalar todos paquetes o   dependencias del proyecto.
    Ingresa desde un navegador a http://127.0.0.1:5000/

### Configuración local

La conexión a MySQL y la clave de sesión se configuran mediante variables de entorno. En PowerShell, antes de iniciar la aplicación, configura al menos la contraseña de MySQL:

```powershell
$env:DB_PASSWORD = "tu contraseña de MySQL"
$env:FLASK_SECRET_KEY = "una clave aleatoria larga"
Set-Location .\my-app
..\env\Scripts\python.exe .\run.py
```

Opcionalmente, configura `DB_HOST` (por defecto `127.0.0.1`), `DB_PORT` (por defecto `3307`), `DB_USER` (por defecto `root`) y `DB_NAME` (por defecto `empresa`). Si no se define `FLASK_SECRET_KEY`, se genera una clave nueva al iniciar la aplicación y las sesiones existentes dejarán de ser válidas tras reiniciarla.

No publiques contraseñas, archivos `.env`, fotos de empleados ni reportes con datos personales.

### Expresiones de Gratitud 🎁

    Comenta a otros sobre este proyecto 📢
    Invita una cerveza 🍺 o un café ☕
    Paypal iamdeveloper86@gmail.com
    Da las gracias públicamente 🤓.

## No olvides SUSCRIBIRTE 👍
