# Vacaciones del equipo

Página web para registrar las vacaciones del equipo y verlas en un calendario mensual.
Está hecha en Python con [Flask](https://flask.palletsprojects.com/) y guarda los datos en SQLite, que ya viene incluido en Python.

![Calendario con personas ficticias](capturas/calendario.png)

## Ejecutarla en Windows

Necesitas Python 3.9 o superior. Si no lo tienes, descárgalo desde [python.org](https://www.python.org/downloads/windows/).

1. Descarga el repositorio desde GitHub (botón **Code** > **Download ZIP**) y descomprímelo.
2. Abre la carpeta `vacaciones` en el Explorador de archivos, escribe `powershell` en la barra de dirección y presiona Enter.
3. Crea un entorno virtual e instala Flask (solo la primera vez):

   ```powershell
   py -m venv .venv
   .venv\Scripts\python -m pip install -r requirements.txt
   ```

4. Opcional: agrega personas ficticias para probar.

   ```powershell
   .venv\Scripts\python cargar_ejemplo.py
   ```

5. Inicia la página y abre <http://127.0.0.1:5000> en el navegador:

   ```powershell
   .venv\Scripts\python app.py
   ```

Para detenerla, presiona `Ctrl + C` en PowerShell. Para volver a usarla, repite solo el paso 5.

## Dónde quedan los datos

Todo se guarda en el archivo `vacaciones.db`, dentro de esta carpeta, y se conserva al reiniciar.

- Para respaldar, detén la página y copia ese archivo.
- Para empezar de cero (por ejemplo, después de probar con los datos ficticios), detén la página y bórralo.
- **No lo subas a GitHub:** este repositorio es público. El archivo `.gitignore` ya lo excluye.

## Qué valida

- El nombre y las dos fechas son obligatorios.
- El término no puede ser anterior al inicio, y el período no puede superar 365 días.
- Una misma persona no puede tener dos períodos que se crucen. Se compara el nombre escrito, así que "Ana Soto" y "Ana Soto P." cuentan como personas distintas.

La lista muestra **días corridos**: no descuenta fines de semana ni feriados.

## Cómo está organizado

| Archivo | Para qué sirve |
| --- | --- |
| `app.py` | Base de datos, validación, calendario y páginas |
| `templates/index.html` | Contenido de la página |
| `static/estilos.css` | Colores y diseño |
| `cargar_ejemplo.py` | Agrega personas ficticias |
| `test_app.py` | Pruebas automáticas: `.venv\Scripts\python -m unittest` |

## Qué falta decidir para publicarla al equipo

Por ahora solo se puede abrir desde el computador donde se ejecuta. **No la publiques en internet así:** no pide contraseña, y cualquiera que entre podría ver, agregar o eliminar registros.

**1. Alojamiento: ¿dónde va a funcionar?**

| Opción | A favor | En contra |
| --- | --- | --- |
| Servidor interno del trabajo | Los datos no salen de la institución | Necesita el apoyo del área de informática |
| [PythonAnywhere](https://help.pythonanywhere.com/pages/FreeAccountsFeatures/) | Pensado para Python; tiene plan gratis | En el plan gratis la página vence cada mes; los datos quedan en un servicio externo |
| [Render](https://render.com/docs/free) | Se conecta con GitHub | El plan gratis borra los archivos locales al reiniciar, incluida la base SQLite; habría que pagar un disco o cambiar de base de datos |

(Planes revisados en diciembre de 2026.)

**2. Acceso: ¿quién puede entrar y qué puede hacer?**

- Una contraseña común para el equipo es lo más simple, pero no permite saber quién hizo cada cambio.
- Una cuenta por persona permite que cada quien modifique solo lo suyo, pero requiere más trabajo.

**3. Reglas del equipo**

- ¿Las vacaciones necesitan aprobación de la jefatura?
- ¿Se deben contar días hábiles, descontando feriados?
- ¿La institución permite guardar los nombres y ausencias en un servicio externo?
