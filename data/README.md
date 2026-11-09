# Datos del caso precargado: Amazonas 2024

Esta carpeta contiene la **fase 1 completa**: respuesta original del servicio público de MINAM, manifiestos con SHA-256, auditoría reproducible y escenario derivado para el futuro motor. Los archivos originales de `raw/` no se editan. La licencia de la **ficha del catálogo** figura como *Open Data Commons Attribution License*; todavía debe confirmarse si sus términos abarcan exactamente la respuesta del servicio ArcGIS usada aquí.

## Fuente y archivos

- **Entidad:** Ministerio del Ambiente del Perú (MINAM).
- **Catálogo:** [Registro histórico georreferenciado de incendios en cobertura vegetal](https://www.datosabiertos.gob.pe/dataset/informaci%C3%B3n-del-registro-hist%C3%B3rico-de-ocurrencias-de-incendios-en-la-cobertura-vegetal).
- **Servicio consultado:** [capa 0 de ArcGIS, Registro histórico 2000–2025](https://geoservidorperu.minam.gob.pe/arcgis/rest/services/Servicios_GeoPERU/ServicioRHI_MINAM/MapServer/0). Filtro literal y parámetros de paginación están en [download_snapshot.py](scripts/download_snapshot.py) y en el [manifiesto original](raw/minam_amazonas_2024_v1/manifest.json).
- **Instantánea:** `minam_amazonas_2024_v1`, capturada el 9/11/2026 a las 05:52 UTC. Archivos de respuesta exactos: `layer_metadata.json`, `count_response.json` y `page_0000.json` en `raw/minam_amazonas_2024_v1/`.
- **Derivación:** [escenario v1](processed/amazonas_2024_cells10km_candidates60_v1/scenario.json), [auditoría JSON](processed/amazonas_2024_cells10km_candidates60_v1/audit.json) y [manifiesto procesado](processed/amazonas_2024_cells10km_candidates60_v1/manifest.json). La explicación de hallazgos está en [audit_report.md](audit_report.md).

El JSON `page_0000.json` tiene SHA-256 `404c09a862bf2edb3c1b9ba3bb702f95aacd7cdb3e4fef196c4fab1747ff88c7`; el escenario derivado tiene SHA-256 `bbb5026389c5d0ee5f32f7b550df5a202dc13a236f9851678667a6a1f54f705a`. Los demás hashes y tamaños están en los manifiestos.

## Diccionario de campos usados

| Campo en la respuesta ArcGIS | Significado para este proyecto | Unidad / estado |
|---|---|---|
| `OBJECTID` | Identificador técnico del registro en la capa | Entero; único en la instantánea. No prueba evento independiente. |
| `FEC_EMERGE` | Fecha textual del registro de emergencia | `dd/mm/aaaa`, validada para 2024. |
| `NOMBDEP`, `NOMBPROV`, `NOMBDIST` | Departamento, provincia y distrito declarados | Texto; el filtro usa `NOMBDEP = 'AMAZONAS'`. No se cotejaron límites políticos con polígonos. |
| `COOR_X`, `COOR_Y` | Longitud y latitud usadas en la derivación | Grados geográficos. Se contrastaron con la geometría solicitada en WGS84 (`outSR=4326`), tolerancia 10 m. La capa por defecto declara UTM 18S (`EPSG:32718`). |
| `COB_AFECTA` | Campo de afectación del servicio | **Unidad y significado del cero no confirmados**. No se usa en las celdas, pesos ni fitness. |
| `geometry.x`, `geometry.y` | Punto geométrico reproyectado solicitado al servicio | Grados WGS84 en esta respuesta; sirve para cotejo, no sustituye el dato original. |

La ficha del catálogo enumera `COORD_X/Y`, mientras que la **capa descargada** entrega `COOR_X/Y`. El código utiliza los nombres observados. Otros campos de la capa permanecen en el archivo original; no se les atribuyen unidades o significado sin revisar su diccionario.

## Regla de derivación v1

1. Validar fecha 2024, departamento Amazonas, coordenadas numéricas y coincidencia aproximada con geometría WGS84. Si falla un dato crítico, el proceso se detiene; no inventa ni elimina registros silenciosamente.
2. Aproximar coordenadas planas en km con `x = 111.32 · longitud · cos(-6°)` y `y = 111.32 · latitud`. La celda es `(floor(x/10), floor(y/10))`. Es una cuadrícula **aproximada de 10 km**, anclada a esa regla, no un polígono oficial ni una proyección de ingeniería.
3. Dar a cada celda ocupada un ID estable y representar su posición por la **media de las coordenadas de los registros** que contiene. Guardar todos los `OBJECTID` de origen. **Peso = 1** para cada celda; no se usa frecuencia de reportes ni `COB_AFECTA` como riesgo.
4. Elegir 60 candidatas entre los centroides con muestreo determinista *farthest-first*: primer sitio = centro de menor longitud; cada siguiente sitio maximiza su distancia al sitio ya elegido más cercano. Empates se resuelven por orden de celda. Las candidatas son **hipotéticas**: el algoritmo no verifica relieve, acceso, propiedad ni instalación posible.
5. Guardar por defecto `K=8` y radio geométrico experimental `35 km`. Esos números no describen capacidades de detección.

La agrupación espacial evita que el **fitness** cuente varias veces una misma celda, pero no demuestra que los reportes dentro de ella sean un único incendio.

## Estructura interna compartida por ambos modos

El escenario precargado usa el mismo contrato que deberá producir el futuro normalizador del modo manual:

```json
{
  "schema_version": "1.0.0",
  "mode": "preloaded",
  "targets": [{"id": "T001", "latitude": -6.0, "longitude": -78.0, "weight": 1}],
  "candidate_sites": [{"id": "S001", "latitude": -6.1, "longitude": -78.1}],
  "parameters": {"k": 1, "radius_km": 35.0}
}
```

El bloque es **solo un ejemplo de forma**, no una fila real. En modo manual `mode` será `manual`, y las listas `targets` y `candidate_sites` tendrán los mismos campos requeridos. Los campos adicionales de procedencia del precargado (`source_objectids`, `grid_index`, `derived_from_target_id`) no alteran el contrato que recibe el optimizador. La validación Pydantic y la conversión manual pertenecen a la fase 2.

## Reproducción sin red

Desde la raíz del proyecto:

```powershell
python -X utf8 data/scripts/verify_case.py
python -X utf8 data/scripts/build_case.py
```

El primer comando comprueba hashes, recuentos, pertenencia de cada registro a una sola celda y unicidad de candidatas. El segundo **recalcula** auditoría y escenario; si una salida ya existente difiere, falla en lugar de sobrescribir la versión v1. Para crear una instantánea nueva desde Internet, usar `python -X utf8 data/scripts/download_snapshot.py --snapshot-id nombre_nuevo` (requiere `requests`); el descargador rechaza un ID existente.
