"""
Analisis de la Lista de Espera CNE (formato SIGTE) de un Servicio de Salud.

Que hace este script
---------------------
1. Carga el Excel exportado desde SIGTE (columnas como RUN, ESPECIALIDAD,
   F_ENTRADA, Tiempo de Espera, Prioridad, etc.).
2. Limpia y normaliza los datos (fechas, numeros, texto, columnas duplicadas).
3. Calcula los dias de espera reales de cada paciente y determina quienes
   siguen vigentes en la lista (no tienen fecha de salida).
4. Genera un resumen ejecutivo por especialidad, prioridad, tramo de espera,
   region, establecimiento y grupo etario.
5. Exporta graficos (PNG) y un informe Excel con el detalle de cada analisis.

Como usarlo
-----------
1. Instala las dependencias una sola vez (en una terminal / CMD / PowerShell):

       pip install pandas openpyxl matplotlib

2. Ejecuta el script pasando la ruta del Excel como argumento. En Windows,
   copia la ruta desde el explorador de archivos, por ejemplo:

       python analizar_lista_espera.py "C:\\Users\\TU_USUARIO\\Desktop\\LISTA DE ESPERA\\LE CNE 01.09.2026.xlsx"

   Si no pasas ninguna ruta, el script buscara un archivo .xlsx en la misma
   carpeta donde se ejecuta.

3. Al terminar, revisa las carpetas 'graficos/' e 'informes/' que se crean
   junto al script.
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # genera imagenes sin necesitar una ventana grafica
import matplotlib.pyplot as plt
import pandas as pd

# ---------------------------------------------------------------------------
# Configuracion general
# ---------------------------------------------------------------------------

# Tramos de tiempo de espera (en dias) usados para clasificar a los pacientes.
TRAMOS_ESPERA = [
    (0, 90, "0-90 dias"),
    (91, 180, "91-180 dias"),
    (181, 365, "181-365 dias"),
    (366, 730, "1-2 anios"),
    (731, float("inf"), "Mas de 2 anios"),
]

# Tramos etarios para el analisis demografico.
TRAMOS_ETARIOS = [
    (0, 14, "Pediatrico (0-14)"),
    (15, 64, "Adulto (15-64)"),
    (65, 130, "Adulto mayor (65+)"),
]

CARPETA_GRAFICOS = Path("graficos")
CARPETA_INFORMES = Path("informes")


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------

def columna(df: pd.DataFrame, nombre: str):
    """Devuelve el nombre de una columna si existe en el DataFrame, o None si
    no esta (avisando por pantalla), para que el resto del analisis siga
    funcionando aunque falte alguna columna en el archivo real."""
    if nombre in df.columns:
        return nombre
    print(f"  (aviso) no se encontro la columna '{nombre}'; ese analisis se omite.")
    return None


def clasificar_tramo(valor, tramos):
    if pd.isna(valor):
        return "Sin dato"
    for minimo, maximo, etiqueta in tramos:
        if minimo <= valor <= maximo:
            return etiqueta
    return "Sin dato"


def guardar_grafico(serie: pd.Series, titulo: str, archivo: str, ylabel="Cantidad de pacientes", top=15, horizontal=False):
    if serie.empty:
        return
    datos = serie.head(top)
    fig, ax = plt.subplots(figsize=(10, 6))
    if horizontal:
        datos.sort_values().plot(kind="barh", ax=ax, color="#2E86AB")
        ax.set_xlabel(ylabel)
    else:
        datos.plot(kind="bar", ax=ax, color="#2E86AB")
        ax.set_ylabel(ylabel)
        plt.xticks(rotation=45, ha="right")
    ax.set_title(titulo)
    fig.tight_layout()
    CARPETA_GRAFICOS.mkdir(exist_ok=True)
    ruta = CARPETA_GRAFICOS / archivo
    fig.savefig(ruta, dpi=150)
    plt.close(fig)
    print(f"  grafico guardado: {ruta}")


def fecha_corte_desde_nombre(ruta: Path) -> datetime:
    """Intenta leer una fecha tipo 01.09.2026 desde el nombre del archivo.
    Si no la encuentra, usa la fecha de hoy."""
    coincidencia = re.search(r"(\d{2})[.\-/](\d{2})[.\-/](\d{4})", ruta.stem)
    if coincidencia:
        dia, mes, anio = coincidencia.groups()
        try:
            return datetime(int(anio), int(mes), int(dia))
        except ValueError:
            pass
    return datetime.now()


# ---------------------------------------------------------------------------
# Carga y limpieza
# ---------------------------------------------------------------------------

def cargar_datos(ruta_excel: Path, hoja=0, fila_encabezado=0) -> pd.DataFrame:
    print(f"Cargando archivo: {ruta_excel}")
    df = pd.read_excel(ruta_excel, sheet_name=hoja, header=fila_encabezado)
    df.columns = [str(c).strip() for c in df.columns]
    print(f"  {len(df)} filas y {len(df.columns)} columnas leidas.")
    return df


def limpiar_datos(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    for col in ["F_ENTRADA", "F_SALIDA", "FECHA_NAC", "FECHA CARTA ENVIADA", "Fecha Vencimiento Carta"]:
        col_real = columna(df, col)
        if col_real:
            df[col_real] = pd.to_datetime(df[col_real], errors="coerce", dayfirst=True)

    col_edad = columna(df, "Edad")
    if col_edad:
        df[col_edad] = pd.to_numeric(df[col_edad], errors="coerce")

    col_tiempo = columna(df, "Tiempo de Espera")
    if col_tiempo:
        df[col_tiempo] = pd.to_numeric(df[col_tiempo], errors="coerce")

    for col in ["ESPECIALIDAD", "Prioridad", "Estado LE", "SEXO", "REGION",
                "Comuna", "Establecimiento Origen", "FONASA/ISAPRE",
                "Alta Prioridad", "ONCOLOGICO"]:
        col_real = columna(df, col)
        if col_real:
            df[col_real] = df[col_real].astype(str).str.strip().str.upper()
            df[col_real] = df[col_real].replace({"NAN": pd.NA, "": pd.NA})

    col_run = columna(df, "RUN")
    if col_run:
        df[col_run] = df[col_run].astype(str).str.strip()

    return df


def calcular_dias_espera(df: pd.DataFrame, fecha_corte: datetime) -> pd.DataFrame:
    """Crea la columna 'dias_espera': usa 'Tiempo de Espera' cuando existe y
    es valida, y completa los datos faltantes calculando F_SALIDA (o la
    fecha de corte si sigue en espera) menos F_ENTRADA."""
    df = df.copy()
    col_tiempo = columna(df, "Tiempo de Espera")
    col_entrada = columna(df, "F_ENTRADA")
    col_salida = columna(df, "F_SALIDA")

    dias_calculados = pd.Series(pd.NA, index=df.index, dtype="Float64")
    if col_entrada:
        if col_salida:
            fecha_fin = df[col_salida].fillna(pd.Timestamp(fecha_corte))
        else:
            fecha_fin = pd.Series(pd.Timestamp(fecha_corte), index=df.index)
        dias_calculados = (fecha_fin - df[col_entrada]).dt.days

    if col_tiempo:
        dias = pd.to_numeric(df[col_tiempo], errors="coerce")
        dias = dias.fillna(dias_calculados)
    else:
        dias = dias_calculados

    df["dias_espera"] = dias
    df["tramo_espera"] = df["dias_espera"].apply(lambda v: clasificar_tramo(v, TRAMOS_ESPERA))
    return df


def marcar_vigentes(df: pd.DataFrame) -> pd.DataFrame:
    """Determina que registros siguen vigentes en la lista de espera."""
    df = df.copy()
    col_salida = columna(df, "F_SALIDA")
    col_estado = columna(df, "Estado LE")

    if col_salida:
        vigente = df[col_salida].isna()
    elif col_estado:
        vigente = df[col_estado].str.contains("ESPERA", case=False, na=False)
    else:
        vigente = pd.Series(True, index=df.index)

    df["en_espera"] = vigente
    return df


# ---------------------------------------------------------------------------
# Analisis
# ---------------------------------------------------------------------------

def resumen_general(df: pd.DataFrame, vigentes: pd.DataFrame) -> pd.DataFrame:
    col_run = columna(df, "RUN")
    filas = {
        "Total de registros en el archivo": len(df),
        "Registros vigentes (en espera)": len(vigentes),
        "Registros con salida/resueltos": len(df) - len(vigentes),
    }
    if col_run:
        filas["Pacientes unicos totales"] = df[col_run].nunique()
        filas["Pacientes unicos en espera"] = vigentes[col_run].nunique()

    if "dias_espera" in vigentes.columns and vigentes["dias_espera"].notna().any():
        d = vigentes["dias_espera"].dropna()
        filas["Dias de espera promedio (vigentes)"] = round(d.mean(), 1)
        filas["Dias de espera mediana (vigentes)"] = round(d.median(), 1)
        filas["Dias de espera maximo (vigentes)"] = int(d.max())

    resumen = pd.DataFrame(list(filas.items()), columns=["Indicador", "Valor"])
    return resumen


def analisis_por_categoria(vigentes: pd.DataFrame, col_nombre: str) -> pd.DataFrame:
    col_real = columna(vigentes, col_nombre)
    if not col_real:
        return pd.DataFrame()

    agrupado = vigentes.groupby(col_real, dropna=True).agg(
        pacientes_en_espera=("dias_espera", "size"),
        dias_espera_promedio=("dias_espera", "mean"),
        dias_espera_mediana=("dias_espera", "median"),
        dias_espera_max=("dias_espera", "max"),
    ).round(1)
    agrupado = agrupado.sort_values("pacientes_en_espera", ascending=False)
    return agrupado


def analisis_tramos(vigentes: pd.DataFrame) -> pd.Series:
    orden = [t[2] for t in TRAMOS_ESPERA] + ["Sin dato"]
    conteo = vigentes["tramo_espera"].value_counts()
    return conteo.reindex(orden).dropna()


def analisis_etario(vigentes: pd.DataFrame) -> pd.Series:
    col_edad = columna(vigentes, "Edad")
    if not col_edad:
        return pd.Series(dtype=int)
    tramos = vigentes[col_edad].apply(lambda v: clasificar_tramo(v, TRAMOS_ETARIOS))
    orden = [t[2] for t in TRAMOS_ETARIOS] + ["Sin dato"]
    return tramos.value_counts().reindex(orden).dropna()


def casos_criticos(vigentes: pd.DataFrame, dias_minimo=730, top=100) -> pd.DataFrame:
    """Pacientes vigentes con mas dias de espera, priorizando alta prioridad
    y sospecha oncologica cuando esas columnas existen."""
    columnas_interes = [c for c in [
        "RUN", "NOMBRES", "PRIMER_APELLIDO", "SEGUNDO_APELLIDO", "Edad",
        "ESPECIALIDAD", "Prioridad", "Alta Prioridad", "ONCOLOGICO",
        "Establecimiento Origen", "REGION", "F_ENTRADA", "dias_espera",
    ] if columna(vigentes, c)]

    criticos = vigentes[vigentes["dias_espera"] >= dias_minimo]
    criticos = criticos.sort_values("dias_espera", ascending=False)
    return criticos[columnas_interes].head(top)


# ---------------------------------------------------------------------------
# Programa principal
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Analiza un archivo de Lista de Espera CNE (formato SIGTE).")
    parser.add_argument("archivo", nargs="?", help="Ruta al archivo Excel de la lista de espera")
    parser.add_argument("--hoja", default=0, help="Nombre o numero de hoja del Excel (por defecto la primera)")
    parser.add_argument("--fila-encabezado", type=int, default=0, help="Fila (desde 0) donde estan los titulos de columna")
    parser.add_argument("--dias-criticos", type=int, default=730, help="Umbral de dias de espera para 'casos criticos' (por defecto 730 = 2 anios)")
    args = parser.parse_args()

    if args.archivo:
        ruta = Path(args.archivo)
    else:
        candidatos = list(Path(".").glob("*.xlsx"))
        if not candidatos:
            print("Debes indicar la ruta del archivo Excel. Ejemplo:")
            print('  python analizar_lista_espera.py "C:\\Users\\TU_USUARIO\\Desktop\\LISTA DE ESPERA\\LE CNE 01.09.2026.xlsx"')
            sys.exit(1)
        ruta = candidatos[0]

    if not ruta.exists():
        print(f"No se encontro el archivo: {ruta}")
        sys.exit(1)

    fecha_corte = fecha_corte_desde_nombre(ruta)
    print(f"Fecha de corte usada para calcular dias de espera: {fecha_corte:%d-%m-%Y}\n")

    df = cargar_datos(ruta, hoja=args.hoja, fila_encabezado=args.fila_encabezado)
    df = limpiar_datos(df)
    df = calcular_dias_espera(df, fecha_corte)
    df = marcar_vigentes(df)
    vigentes = df[df["en_espera"]].copy()

    print("\n=== RESUMEN GENERAL ===")
    resumen = resumen_general(df, vigentes)
    print(resumen.to_string(index=False))

    print("\n=== TOP ESPECIALIDADES CON MAS PACIENTES EN ESPERA ===")
    por_especialidad = analisis_por_categoria(vigentes, "ESPECIALIDAD")
    if not por_especialidad.empty:
        print(por_especialidad.head(15).to_string())
        guardar_grafico(por_especialidad["pacientes_en_espera"], "Top especialidades en espera", "especialidades.png", horizontal=True)

    print("\n=== DISTRIBUCION POR PRIORIDAD ===")
    por_prioridad = analisis_por_categoria(vigentes, "Prioridad")
    if not por_prioridad.empty:
        print(por_prioridad.to_string())
        guardar_grafico(por_prioridad["pacientes_en_espera"], "Pacientes en espera por prioridad", "prioridad.png")

    print("\n=== DISTRIBUCION POR TRAMO DE TIEMPO DE ESPERA ===")
    tramos = analisis_tramos(vigentes)
    print(tramos.to_string())
    guardar_grafico(tramos, "Pacientes en espera por tramo de tiempo", "tramos_espera.png")

    print("\n=== DISTRIBUCION POR REGION ===")
    por_region = analisis_por_categoria(vigentes, "REGION")
    if not por_region.empty:
        print(por_region.to_string())
        guardar_grafico(por_region["pacientes_en_espera"], "Pacientes en espera por region", "region.png", horizontal=True)

    print("\n=== TOP ESTABLECIMIENTOS DE ORIGEN ===")
    por_establecimiento = analisis_por_categoria(vigentes, "Establecimiento Origen")
    if not por_establecimiento.empty:
        print(por_establecimiento.head(10).to_string())
        guardar_grafico(por_establecimiento["pacientes_en_espera"], "Top establecimientos de origen", "establecimientos.png", horizontal=True)

    print("\n=== DISTRIBUCION POR GRUPO ETARIO ===")
    etario = analisis_etario(vigentes)
    if not etario.empty:
        print(etario.to_string())
        guardar_grafico(etario, "Pacientes en espera por grupo etario", "grupo_etario.png")

    print(f"\n=== CASOS CRITICOS (espera >= {args.dias_criticos} dias) ===")
    criticos = casos_criticos(vigentes, dias_minimo=args.dias_criticos)
    print(f"  {len(criticos)} pacientes vigentes superan el umbral.")

    # --- Exportar informe Excel ---
    CARPETA_INFORMES.mkdir(exist_ok=True)
    nombre_informe = CARPETA_INFORMES / f"informe_lista_espera_{fecha_corte:%Y%m%d}.xlsx"
    with pd.ExcelWriter(nombre_informe, engine="openpyxl") as writer:
        resumen.to_excel(writer, sheet_name="Resumen", index=False)
        if not por_especialidad.empty:
            por_especialidad.to_excel(writer, sheet_name="Por Especialidad")
        if not por_prioridad.empty:
            por_prioridad.to_excel(writer, sheet_name="Por Prioridad")
        tramos.to_frame("pacientes_en_espera").to_excel(writer, sheet_name="Tramos de Espera")
        if not por_region.empty:
            por_region.to_excel(writer, sheet_name="Por Region")
        if not por_establecimiento.empty:
            por_establecimiento.to_excel(writer, sheet_name="Por Establecimiento")
        if not etario.empty:
            etario.to_frame("pacientes_en_espera").to_excel(writer, sheet_name="Grupo Etario")
        criticos.to_excel(writer, sheet_name="Casos Criticos", index=False)

    print(f"\nInforme Excel generado en: {nombre_informe}")
    print(f"Graficos generados en: {CARPETA_GRAFICOS}/")


if __name__ == "__main__":
    main()
