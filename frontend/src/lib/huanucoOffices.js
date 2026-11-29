/**
 * Oficios del modelo etnohistórico QU1001 (visita 1549 / Alejo Rojas).
 * Valores alineados a la ficha moderna Huánuco.
 *
 * COLOR: asignación analítica del modelo (la visita colonial no registra colores).
 */
export const COLOR_POLICY_NOTE =
  'Los colores del modelo QU1001 son asignación analítica; la fuente colonial no los registra.'

/** Seis géneros locales del sistema madre (exposición del modelo). */
export const LOCAL_CATEGORIES = [
  'Extractores',
  'Tejedores',
  'Pastores',
  'Productores',
  'Cazadores',
  'Artesanos',
]

export const HUANUCO_OFFICES = [
  { order: 1, oficio: 'Albañiles', bloque: 'estatal', valor: 400, color: 'W' },
  { order: 2, oficio: 'Agricultores (chácaras Cuzco)', bloque: 'estatal', valor: 400, color: 'W:KB' },
  {
    order: 3,
    oficio: 'Yanaconas de Huayna Cápac',
    bloque: 'estatal',
    valor: 150,
    color: 'KB',
    subsidiaria: { order: '3.1', oficio: 'Yanaconas (subsidiaria)', valor: 10, color: 'BL' },
  },
  {
    order: 4,
    oficio: 'Guarda del cuerpo de Túpac Inca Yupanqui',
    bloque: 'estatal',
    valor: 150,
    color: 'KB',
    subsidiaria: { order: '4.1', oficio: 'Yanaconas (subsidiaria)', valor: 20, color: 'BL' },
  },
  { order: 5, oficio: 'Mitmas a Chachapoyas', bloque: 'estatal', valor: 200, color: 'W' },
  { order: 6, oficio: 'Mitmas a Quito', bloque: 'estatal', valor: 200, color: 'W' },
  { order: 7, oficio: 'Mineros de oro', bloque: 'local', valor: 120, color: 'AB', categoria: 'Extractores' },
  { order: 8, oficio: 'Mineros de plata', bloque: 'local', valor: 60, color: 'AB', categoria: 'Extractores' },
  { order: 9, oficio: 'Recolectores de plumas', bloque: 'local', valor: 120, color: 'AB', categoria: 'Extractores' },
  { order: 10, oficio: 'Recolectores de miel', bloque: 'local', valor: 60, color: 'AB', categoria: 'Extractores' },
  { order: 11, oficio: 'Tejedores (cumbicos)', bloque: 'local', valor: 400, color: 'W', categoria: 'Tejedores' },
  { order: 12, oficio: 'Tintoreros', bloque: 'local', valor: 40, color: 'W', categoria: 'Tejedores' },
  { order: 13, oficio: 'Guardas de ganado', bloque: 'local', valor: 240, color: 'AB', categoria: 'Pastores' },
  { order: 14, oficio: 'Guardas de maíz', bloque: 'local', valor: 40, color: 'W', categoria: 'Productores' },
  { order: 15, oficio: 'Siembra de ají', bloque: 'local', valor: 40, color: 'W', categoria: 'Productores' },
  { order: 16, oficio: 'Hacer sal', bloque: 'local', valor: 40, color: 'W', categoria: 'Productores' },
  { order: 17, oficio: 'Hacer coca', bloque: 'local', valor: 60, color: 'W', categoria: 'Productores' },
  { order: 18, oficio: 'Cazadores de venados', bloque: 'local', valor: 40, color: 'AB', categoria: 'Cazadores' },
  { order: 19, oficio: 'Zapateros (suelas)', bloque: 'local', valor: 40, color: 'W', categoria: 'Artesanos' },
  { order: 20, oficio: 'Carpinteros', bloque: 'local', valor: 40, color: 'W', categoria: 'Artesanos' },
  { order: 21, oficio: 'Alfareros (olleros)', bloque: 'local', valor: 40, color: 'W', categoria: 'Artesanos' },
  { order: 22, oficio: 'Guardas de tambo', bloque: 'excluido', valor: 68, color: 'BL' },
  { order: 23, oficio: 'Cargadores / servicio de tambo', bloque: 'excluido', valor: 40, color: 'GG' },
  { order: 24, oficio: 'Guardas de las vírgenes del Inca', bloque: 'excluido', valor: 40, color: 'GG' },
  { order: 25, oficio: 'Soldados y hamaqueros', bloque: 'estatal', valor: 500, color: 'W' },
  { order: 26, oficio: 'Agricultores y otros servicios (local)', bloque: 'local', valor: 500, color: 'W:KB' },
]

export const BLOCK_LABEL = {
  estatal: 'Estatal',
  local: 'Local',
  excluido: 'Fuera de suma',
}
