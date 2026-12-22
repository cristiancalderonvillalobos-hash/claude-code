# Vacaciones del equipo

Página web para registrar las vacaciones del equipo y ver quién está fuera y cuándo.
Funciona con Google Apps Script y guarda los datos en una planilla de Google Sheets. No hay que instalar nada ni pagar alojamiento.

![Página con iniciales ficticias](capturas/pagina.png)

| Archivo | Para qué sirve |
| --- | --- |
| `Codigo.gs` | Lee y escribe en la planilla, y valida los datos |
| `index.html` | La página que ve el equipo |

## Instalarla

**1. Crear la planilla y pegar el código**

1. Crea una planilla nueva en <https://sheets.new> y ponle un nombre, por ejemplo "Vacaciones del equipo".
2. En el menú, abre **Extensiones > Apps Script**.
3. En el archivo que aparece (`Código.gs`), borra todo y pega el contenido de `Codigo.gs`.
4. Junto a "Archivos", presiona **+ > HTML** y escribe el nombre `index` (sin `.html`, y en minúsculas). Borra lo que trae y pega el contenido de `index.html`.
5. Guarda con `Ctrl + S`.

**2. Preparar la planilla**

1. Arriba, elige la función `configurar` y presiona **Ejecutar**.
2. Google pedirá permiso. Como el código es tuyo y Google no lo ha revisado, puede avisar que la app no está verificada: entra en **Configuración avanzada** y continúa a tu proyecto.
3. Vuelve a la planilla: ahora tiene las hojas `Registros`, `Feriados` y `Config`.

**3. Publicar la página**

1. En Apps Script, presiona **Implementar > Nueva implementación**.
2. En el engranaje, elige **Aplicación web**.
3. En "Ejecutar como", elige **Yo**. En "Quién tiene acceso", elige **Solo yo** para probarla primero.
4. Presiona **Implementar** y abre el enlace que termina en `/exec`.

Registra una vacación de prueba, revisa que aparezca en la hoja `Registros` y recarga la página. Después elimínala.

## Compartirla con el equipo

Hay dos formas. Se cambian en **Implementar > Gestionar implementaciones > Editar** (el lápiz).

| | Ejecutar como | Quién tiene acceso | Qué pasa |
| --- | --- | --- | --- |
| **Simple** | Yo | Cualquier usuario con cuenta de Google | El equipo solo necesita el enlace, y no ve la planilla. Cualquiera que consiga el enlace puede ver, agregar, editar y eliminar registros. |
| **Restringida** | Usuario que accede a la aplicación web | Cualquier usuario con cuenta de Google | Solo sirve para las personas con quienes compartas la planilla como editoras. Cada una debe aceptar los permisos la primera vez. |

Si tu cuenta es de una institución con Google Workspace, también puede aparecer la opción de dar acceso solo a personas de esa institución.

En ambos casos, cualquiera del equipo puede editar o eliminar los registros de los demás. Si se borra algo por error, recupéralo en la planilla con **Archivo > Historial de versiones**.

## Cambiar datos en la planilla

- **Feriados:** agrega o corrige filas en la hoja `Feriados`. Ya vienen los nacionales de Chile de 2026, 2027 y hasta marzo de 2028, sin los regionales.
- **Rango de fechas:** cámbialo en la hoja `Config`. Si agregas otro año, suma también sus feriados y agrégalo al selector de año en `index.html`.
- **Registros:** es mejor agregarlos desde la página. Si corriges una fila a mano, no cambies la columna `ID`.

Escribe las fechas como `AAAA-MM-DD`, por ejemplo `2027-01-05`. La página no muestra las filas con fechas mal escritas o sin `ID`.

## Cambiar el código

Después de editar y guardar, los cambios no llegan solos al enlace del equipo. Ve a **Implementar > Gestionar implementaciones > Editar**, elige **Nueva versión** y presiona **Implementar**. El enlace sigue siendo el mismo.
