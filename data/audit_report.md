# Auditoría de la instantánea MINAM Amazonas 2024 — fase 1

**Fecha de captura:** 9/11/2026, 05:52 UTC. **Fuente:** [servicio ArcGIS MINAM, capa 0](https://geoservidorperu.minam.gob.pe/arcgis/rest/services/Servicios_GeoPERU/ServicioRHI_MINAM/MapServer/0). **Consulta:** `NOMBDEP = 'AMAZONAS' AND FEC_EMERGE LIKE '%2024'`. Este reporte deriva de [audit.json](processed/amazonas_2024_cells10km_candidates60_v1/audit.json); [build_case.py](scripts/build_case.py) lo reproduce.

| Comprobación | Resultado |
|---|---:|
| Filas devueltas y descargadas | 559 |
| `OBJECTID` distintos | 559 |
| Pares exactos `COOR_X/COOR_Y` distintos | 559 |
| Nulos en fecha, departamento, provincia, distrito, coordenadas y `COB_AFECTA` | 0 en cada uno |
| Fechas inválidas o fuera de 2024 | 0 |
| Coordenadas fuera del control amplio de Perú | 0 |
| Discrepancias mayores de 10 m entre atributos y geometría reproyectada | 0 |
| Fechas mínima y máxima | 27/03/2024 y 26/11/2024 |
| `COB_AFECTA = 0` | **520 de 559** |
| `COB_AFECTA > 0` | 39 de 559 |
| Celdas ocupadas con la regla v1 | 129 |
| Sitios candidatos hipotéticos generados | 60 |

**Registros por provincia:** Bagua 30; Bongará 75; Chachapoyas 147; Condorcanqui 11; Luya 173; Rodríguez de Mendoza 37; Utcubamba 86. **Por mes:** marzo 26, abril 4, junio 12, julio 55, agosto 48, septiembre 241, octubre 51, noviembre 122. No hay registros de esta consulta para los demás meses; ello no demuestra ausencia de incendios.

### Duplicación y cercanía espacial

No hay IDs ni pares de coordenadas exactamente repetidos. **Sí hay proximidad:** 51 pares de registros del mismo día están a 1 km o menos; 50 pares de días distintos también. A 5 km o menos hay 439 pares del mismo día y 1167 de días distintos. Son **pares**, no una cantidad de incendios duplicados: varios pares pueden compartir registros y las ubicaciones pueden reflejar un mismo episodio o varios. Se conserva cada fila original; la celda recibe un solo peso en el fitness.

### Variables excluidas e incertidumbre

`COB_AFECTA` tiene máximo 9400 y muchos ceros, pero su **unidad y el significado de cero no se verificaron** en documentación del servicio. Ningún cero se interpreta como «sin daño». El campo no contribuye a la selección ni al fitness. Tampoco hay altura de torre, línea de visión, aptitud de terreno, distancia por carretera o capacidad de sensor. El nombre `AMAZONAS` se filtra por atributo; no se hizo una unión con el límite departamental oficial.

### Conclusión de fase 1

La instantánea es suficiente para un **caso académico de cobertura geométrica experimental** con 129 celdas y 60 alternativas reproducibles. No alcanza para decidir ubicación real de infraestructura o estimar detección y reducción de incendios. Antes del experimento final se deberá probar sensibilidad al tamaño de celda y al radio, y registrar cómo cambia el resultado con otras reglas de generación de candidatas.
