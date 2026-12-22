/**
 * Vacaciones del equipo: lado del servidor.
 *
 * Guarda los datos en esta planilla de Google Sheets. Lo que se ve en pantalla
 * está en index.html, que llama a listar(), guardar() y eliminar().
 *
 * La primera vez, ejecuta configurar() desde el editor: crea las tres hojas.
 */

const HOJAS = {
  Registros: ['ID', 'Iniciales', 'Desde', 'Hasta'],
  Feriados: ['Fecha', 'Nombre'],
  Config: ['Dato', 'Valor'],
};

// Valores iniciales. Después de configurar(), se cambian en la planilla, no aquí.
const CONFIG_INICIAL = [
  ['Fecha mínima', '2026-01-01'],
  ['Fecha máxima', '2028-03-31'],
];

// Feriados nacionales de Chile (sin los regionales). Para revisar: https://www.feriados.cl/
const FERIADOS_INICIALES = [
  ['2026-01-01', 'Año Nuevo'],
  ['2026-04-03', 'Viernes Santo'],
  ['2026-04-04', 'Sábado Santo'],
  ['2026-05-01', 'Día del Trabajo'],
  ['2026-05-21', 'Glorias Navales'],
  ['2026-06-21', 'Pueblos Indígenas'],
  ['2026-06-29', 'San Pedro y San Pablo'],
  ['2026-07-16', 'Virgen del Carmen'],
  ['2026-08-15', 'Asunción de la Virgen'],
  ['2026-09-18', 'Independencia Nacional'],
  ['2026-09-19', 'Glorias del Ejército'],
  ['2026-10-12', 'Encuentro de Dos Mundos'],
  ['2026-10-31', 'Iglesias Evangélicas y Protestantes'],
  ['2026-11-01', 'Todos los Santos'],
  ['2026-12-08', 'Inmaculada Concepción'],
  ['2026-12-25', 'Navidad'],
  ['2027-01-01', 'Año Nuevo'],
  ['2027-03-26', 'Viernes Santo'],
  ['2027-03-27', 'Sábado Santo'],
  ['2027-05-01', 'Día del Trabajo'],
  ['2027-05-21', 'Glorias Navales'],
  ['2027-06-21', 'Pueblos Indígenas'],
  ['2027-06-28', 'San Pedro y San Pablo'],
  ['2027-07-16', 'Virgen del Carmen'],
  ['2027-08-15', 'Asunción de la Virgen'],
  ['2027-09-17', 'Feriado adicional de Fiestas Patrias'],
  ['2027-09-18', 'Independencia Nacional'],
  ['2027-09-19', 'Glorias del Ejército'],
  ['2027-10-11', 'Encuentro de Dos Mundos'],
  ['2027-10-31', 'Iglesias Evangélicas y Protestantes'],
  ['2027-11-01', 'Todos los Santos'],
  ['2027-12-08', 'Inmaculada Concepción'],
  ['2027-12-25', 'Navidad'],
  ['2028-01-01', 'Año Nuevo'],
];


// ---------- Preparar la planilla ----------

/** Crea las hojas que falten. No toca las que ya existen, así que se puede repetir. */
function configurar() {
  crearHoja('Registros', []);
  crearHoja('Feriados', FERIADOS_INICIALES);
  crearHoja('Config', CONFIG_INICIAL);
}

function crearHoja(nombre, filas) {
  const planilla = SpreadsheetApp.getActiveSpreadsheet();
  if (planilla.getSheetByName(nombre)) return;

  const titulos = HOJAS[nombre];
  const hoja = planilla.insertSheet(nombre);
  // '@' es el formato "texto sin formato". Evita que Sheets cambie las fechas
  // según el idioma o la zona horaria.
  hoja.getRange(1, 1, hoja.getMaxRows(), titulos.length).setNumberFormat('@');
  hoja.getRange(1, 1, filas.length + 1, titulos.length).setValues([titulos, ...filas]);
  hoja.getRange(1, 1, 1, titulos.length).setFontWeight('bold');
  hoja.setFrozenRows(1);
}


// ---------- Funciones que usa la página ----------

/** Muestra la página cuando alguien abre el enlace. */
function doGet() {
  return HtmlService.createHtmlOutputFromFile('index')
    .setTitle('Vacaciones del equipo')
    .addMetaTag('viewport', 'width=device-width, initial-scale=1');
}

/** Devuelve todo lo que la página necesita para dibujarse. */
function listar() {
  const { min, max } = leerRango();
  return {
    registros: leerRegistros().map(({ id, ini, desde, hasta }) => ({ id, ini, desde, hasta })),
    feriados: leerFeriados(),
    min,
    max,
  };
}

/** Crea un periodo nuevo o, si viene un id, modifica el que ya existe. */
function guardar(datos) {
  return conBloqueo(() => {
    const id = datos.id || null;
    const ini = String(datos.ini || '').trim().toUpperCase().normalize('NFC');
    const desde = aFecha(datos.desde);
    const hasta = aFecha(datos.hasta);
    const registros = leerRegistros();

    const error = buscarError(registros, id, ini, desde, hasta);
    if (error) return { error };

    const hoja = abrirHoja('Registros');
    let fila;
    if (id) {
      const actual = registros.find(r => r.id === id);
      if (!actual) return { error: 'Ese registro ya no existe. Cancela la edición.' };
      fila = actual.fila;
    } else {
      fila = hoja.getLastRow() + 1;
      if (fila > hoja.getMaxRows()) hoja.insertRowAfter(hoja.getMaxRows());
    }
    hoja.getRange(fila, 1, 1, 4)
      .setNumberFormat('@')
      .setValues([[id || Utilities.getUuid(), ini, desde, hasta]]);
    return listar();
  });
}

function eliminar(id) {
  return conBloqueo(() => {
    const registro = leerRegistros().find(r => r.id === id);
    if (registro) abrirHoja('Registros').deleteRow(registro.fila);
    return listar();
  });
}


// ---------- Validación ----------
// La página ya revisa los datos, pero aquí se revisan otra vez: otra persona
// pudo registrar algo hace un momento.

/** Devuelve un mensaje si los datos no sirven, o null si están bien. */
function buscarError(registros, id, ini, desde, hasta) {
  const { min, max } = leerRango();
  if (!/^[A-ZÑÁÉÍÓÚÜ]{2,4}$/.test(ini)) return 'Escribe entre 2 y 4 letras en las iniciales.';
  // Las fechas AAAA-MM-DD se pueden comparar como texto.
  if (!desde || !hasta || desde < min || hasta > max) return `Usa fechas entre el ${min} y el ${max}.`;
  if (hasta < desde) return 'La fecha hasta debe ser igual o posterior a la fecha desde.';
  if (!tieneDiaHabil(desde, hasta)) return 'Ese periodo no incluye ningún día hábil.';

  const choque = registros.find(
    r => r.id !== id && r.ini === ini && r.desde <= hasta && r.hasta >= desde
  );
  return choque ? `${ini} ya tiene un periodo del ${choque.desde} al ${choque.hasta}.` : null;
}

/** Indica si hay al menos un día de lunes a viernes que no sea feriado. */
function tieneDiaHabil(desde, hasta) {
  const feriados = leerFeriados();
  const dia = new Date(desde + 'T00:00:00Z');
  for (let texto = desde; texto <= hasta; ) {
    const finDeSemana = [0, 6].includes(dia.getUTCDay());
    if (!finDeSemana && !feriados[texto]) return true;
    dia.setUTCDate(dia.getUTCDate() + 1);
    texto = dia.toISOString().slice(0, 10);
  }
  return false;
}


// ---------- Leer la planilla ----------

function abrirHoja(nombre) {
  const hoja = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(nombre);
  if (!hoja) throw new Error(`Falta la hoja "${nombre}". Ejecuta la función configurar.`);
  return hoja;
}

/** Devuelve las filas de una hoja, sin los títulos. */
function leerFilas(nombre) {
  return abrirHoja(nombre).getDataRange().getValues().slice(1);
}

/** Lee los registros. Omite las filas incompletas o con fechas mal escritas. */
function leerRegistros() {
  return leerFilas('Registros')
    .map(([id, ini, desde, hasta], i) => ({
      id: String(id),
      ini: String(ini).trim().toUpperCase(),
      desde: aFecha(desde),
      hasta: aFecha(hasta),
      fila: i + 2, // +1 por los títulos y +1 porque Sheets cuenta desde 1
    }))
    .filter(r => r.id && r.ini && r.desde && r.hasta);
}

/** Devuelve los feriados así: { '2026-12-25': 'Navidad', ... } */
function leerFeriados() {
  const feriados = {};
  for (const [fecha, nombre] of leerFilas('Feriados')) {
    if (aFecha(fecha)) feriados[aFecha(fecha)] = String(nombre) || 'Feriado';
  }
  return feriados;
}

function leerRango() {
  const config = Object.fromEntries(leerFilas('Config'));
  const min = aFecha(config['Fecha mínima']);
  const max = aFecha(config['Fecha máxima']);
  if (!min || !max) throw new Error('Revisa las fechas mínima y máxima en la hoja Config.');
  return { min, max };
}

/**
 * Convierte una celda en texto AAAA-MM-DD, o devuelve null si no es una fecha.
 * También acepta DD-MM-AAAA y DD/MM/AAAA, por si alguien escribe en la planilla.
 */
function aFecha(valor) {
  if (valor instanceof Date) {
    const zona = SpreadsheetApp.getActiveSpreadsheet().getSpreadsheetTimeZone();
    return Utilities.formatDate(valor, zona, 'yyyy-MM-dd');
  }
  let texto = String(valor || '').trim();
  const partes = texto.match(/^(\d{1,2})[-/](\d{1,2})[-/](\d{4})$/);
  if (partes) texto = `${partes[3]}-${partes[2].padStart(2, '0')}-${partes[1].padStart(2, '0')}`;
  if (!/^\d{4}-\d{2}-\d{2}$/.test(texto)) return null;

  // Descarta fechas que no existen, como el 30 de febrero.
  const fecha = new Date(texto + 'T00:00:00Z');
  return !isNaN(fecha) && fecha.toISOString().slice(0, 10) === texto ? texto : null;
}

/** Hace esperar a los demás mientras alguien guarda, para no mezclar cambios. */
function conBloqueo(accion) {
  const bloqueo = LockService.getScriptLock();
  bloqueo.waitLock(10000); // espera hasta 10 segundos
  try {
    const resultado = accion();
    SpreadsheetApp.flush(); // termina de escribir antes de dar el turno
    return resultado;
  } finally {
    bloqueo.releaseLock();
  }
}
