# Análisis de Lista de Espera CNE (formato SIGTE)

Script en Python para analizar el archivo Excel de lista de espera exportado
desde SIGTE (columnas como `RUN`, `ESPECIALIDAD`, `F_ENTRADA`, `Tiempo de
Espera`, `Prioridad`, etc.).

## 1. Instalar dependencias (solo una vez)

Abre una terminal (CMD, PowerShell o similar) y ejecuta:

```bash
pip install -r requirements.txt
```

## 2. Ejecutar el análisis

Copia la ruta completa de tu archivo Excel (por ejemplo, desde el
Explorador de Windows) y ejecútala así:

```bash
python analizar_lista_espera.py "C:\Users\TU_USUARIO\Desktop\LISTA DE ESPERA\LE CNE 01.09.2026.xlsx"
```

Si tu Excel tiene los datos en otra hoja o los encabezados no están en la
primera fila, puedes indicarlo con:

```bash
python analizar_lista_espera.py "ruta\al\archivo.xlsx" --hoja "Hoja1" --fila-encabezado 1
```

## 3. Resultados

El script imprime en pantalla un resumen ejecutivo y además genera:

- `graficos/` → gráficos PNG (especialidades, prioridad, tramos de espera,
  región, establecimientos, grupo etario).
- `informes/` → un Excel (`informe_lista_espera_<fecha>.xlsx`) con una hoja
  por cada análisis, incluyendo un listado de "casos críticos" (pacientes
  vigentes con más tiempo de espera).

## Qué analiza

- **Resumen general**: total de registros, pacientes únicos, vigentes vs.
  con salida, y estadísticas de días de espera.
- **Por especialidad**: qué especialidades concentran más pacientes
  esperando y con qué tiempo promedio.
- **Por prioridad**: distribución y tiempos de espera según prioridad
  clínica.
- **Por tramo de espera**: 0-90, 91-180, 181-365, 1-2 años, más de 2 años.
- **Geográfico**: por región y por establecimiento de origen.
- **Demográfico**: por grupo etario (pediátrico, adulto, adulto mayor).
- **Casos críticos**: pacientes vigentes con más días de espera (umbral
  configurable con `--dias-criticos`, por defecto 730 días = 2 años).

## Notas sobre el archivo SIGTE

Este export trae varias columnas repetidas (por ejemplo `F_SALIDA`,
`C_SALIDA`, `SIGTE_ID`) porque combina un bloque de "entrada" y otro de
"salida/contacto". El script usa siempre la **primera** aparición de cada
columna para el análisis principal. Si tus datos reales requieren usar la
segunda aparición (la que pandas nombra con sufijo `.1`, por ejemplo
`F_SALIDA.1`), avísame para ajustar el script.

También es tolerante a columnas faltantes: si alguna columna no está en tu
archivo, el script lo avisa por consola y simplemente omite ese análisis en
particular, sin detenerse.
