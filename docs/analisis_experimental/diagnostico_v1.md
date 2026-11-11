# Diagnóstico exploratorio de cobertura y cuatro corridas — v1

**Estado:** análisis exploratorio reproducible. Estas ejecuciones no constituyen las cuatro corridas académicas finales archivadas. No se modificaron el CSV/servicio MINAM congelado, el caso procesado v1, el fitness ni los operadores del backend.

## Datos y comprobaciones

- Caso: `amazonas_minam_2024_cells10km_candidates60_v1`; SHA-256 de `scenario.json`: `bbb5026389c5d0ee5f32f7b550df5a202dc13a236f9851678667a6a1f54f705a`.
- El verificador del caso comprueba 559 registros fuente, 129 celdas con ID e índice de cuadrícula únicos, asignación única de los 559 identificadores fuente y 60 candidatas con ID y coordenadas únicos. **Celdas distintas no significa incendios independientes.**
- `build_coverage_matrix` calcula distancias haversine entre las coordenadas congeladas y compara `distancia ≤ radio`. El análisis comprueba dimensiones 129 × 60, IDs, radio y cada decisión booleana frente a la distancia almacenada. `evaluate_chromosome` rechaza una matriz con IDs, coordenadas o radio distintos.
- El fitness une los conjuntos de celdas cubiertas; cada celda entra una vez aunque varios sitios la alcancen. Se comprobó `fitness = covered_count = cantidad de IDs cubiertos únicos` en las 140 ejecuciones exploratorias del AG y con las pruebas existentes de solapamiento.
- La matriz contiene 164, 331, 560, 832 y 1441 aristas para radios 10, 15, 20, 25 y 35 km, respectivamente. Con 10 km, 128/129 celdas son alcanzables por *algún* candidato; con los demás radios, 129/129. Esta cifra es un techo individual, **no** garantiza que K sitios puedan cubrirlas todas.

## Barrida de sensibilidad

Se evaluaron las 35 combinaciones de `K = 2…8` y radios `10, 15, 20, 25, 35 km`. Cada combinación conserva las 129 celdas y 60 candidatas, usa las cuatro configuraciones de la API con semilla 42 y compara voraz marginal, mejor de 50 selecciones aleatorias y exacto por enumeración cuando `K ≤ 3`. El archivo [sensitivity_v1.json](sensitivity_v1.json) contiene parámetros, resultados, ubicaciones, primera generación y evaluaciones. El tiempo depende del equipo.

| Radio | K=8: voraz | K=8: aleatorio (50) | K=8: AG corridas 1–4 | Lectura |
|---:|---:|---:|---|---|
| 10 km | 33 | 26 | 33, 33, 33, 33 | Cobertura limitada por el radio. |
| 15 km | 57 | 47 | 59, 59, 58, 59 | Diferencia pequeña entre configuraciones. |
| 20 km | 96 | 74 | 96, 97, 94, 96 | Diferencias visibles sin saturación. |
| 25 km | 110 | 93 | 112, 113, 113, 112 | Cobertura alta, todavía no total. |
| 35 km | 129 | 111 | 129, 129, 129, 129 | Saturación del fitness. |

En 20 de 35 escenarios las cuatro configuraciones empataron en fitness; en 15 variaron. En 19 de 35, alguna corrida del AG superó al voraz; en 5, alguna quedó por debajo. Son comparaciones con **una semilla**, no frecuencias de rendimiento general. Para `K=2` y `K=3`, la enumeración exacta comprobó 10 instancias; por ejemplo, a 25 km el óptimo fue 43 y 61 celdas, frente a 41 y 59 del voraz. La búsqueda exacta exhaustiva del backend no se ejecuta para K mayores por el límite de 100 000 combinaciones.

## Dificultad del caso original

Con `K=8, radio=35 km`, el voraz y las cuatro corridas del AG alcanzan 129/129. El AG llega por primera vez a esa cobertura en las generaciones **19, 21, 69 y 19**, respectivamente: no siempre en la población inicial, pero las curvas permanecen planas gran parte de 100 o 300 generaciones. Las corridas 1 y 4 eligen los mismos sitios; las otras llegan al mismo fitness con conjuntos distintos. La cuarta invierte 15 050 evaluaciones frente a 5 050 de la primera sin mejorar la cobertura. Este caso sirve para demostrar saturación y empates, pero discrimina poco entre configuraciones.

La dificultad cambia principalmente con **radio y K**, porque alteran la matriz o cuántas columnas pueden unirse. Población, mutación y generaciones cambian la búsqueda y su costo, pero no el conjunto factible ni el óptimo matemático. Las candidatas se derivaron de celdas objetivo; por eso el gran radio de 35 km produce muchas superposiciones. Las 60 candidatas son hipotéticas, no ubicaciones factibles de torres verificadas.

## Escenario recomendado para el experimento académico

**Conservar el caso v1 y sus 60 candidatas; utilizar `K=8, radio=20 km` como configuración experimental versionada.** Criterio de selección independiente de la victoria del AG: mantener el K original y elegir el menor radio de la malla donde el voraz cubra al menos 50 % de las celdas, sin llegar a 100 %. Con 15 km llega a 57/129 (44,2 %); con 20 km llega a 96/129 (74,4 %). Solo cambia el radio respecto del caso predeterminado. El criterio se formuló después de la barrida exploratoria y debe fijarse antes de las corridas que se reporten como finales; no es una regla oficial.

Con semilla 42, el AG obtuvo **96, 97, 94 y 96** celdas en las corridas 1–4; el voraz obtuvo **96** y la selección aleatoria de 50 muestras **74**. La corrida 2 mejora al voraz por **una** celda; la 1 y la 4 lo igualan; la 3 queda dos celdas por debajo. La referencia adicional con `scipy.optimize.milp` certificó **97 celdas** con brecha de optimalidad 0. Por tanto, la corrida 2 encontró un óptimo de esta formulación, pero no se puede generalizar que la configuración 2 sea superior. La API actual no incluye ese solver: su campo `exact` seguirá vacío para esta instancia y la interfaz no presenta el 97 como «exacto» del backend.

| Corrida | Fitness | Primera generación con fitness final | Evaluaciones al cierre de esa generación | Evaluaciones totales |
|---:|---:|---:|---:|---:|
| 1 · base | 96 | 46 | 2350 | 5050 |
| 2 · población 100 | 97 | 22 | 2300 | 10100 |
| 3 · mutación 0,05 | 94 | 63 | 3200 | 5050 |
| 4 · generaciones 300 | 96 | 46 | 2350 | 15050 |

El historial registra el mejor valor **al cierre** de cada generación. Las «evaluaciones al cierre» son una cota superior para la primera evaluación que encontró ese valor; el backend no registra el índice exacto dentro de la generación. La corrida 4 reproduce el mismo mejor cromosoma de la 1 y consume tres veces las evaluaciones. El tiempo de pared se registra en JSON, pero no es estable entre máquinas o cargas.

Como control adicional exploratorio, se ejecutaron **10 semillas (0–9)** por configuración en K=8, 20 km. Fitness medios: **95,6; 96,5; 93,6; 96,2**. Alcanzaron el óptimo certificado de 97 en **1, 7, 0 y 3** semillas, respectivamente. Estas repeticiones muestran variabilidad; no se planificaron como prueba de hipótesis ni justifican superioridad estadística. Los resultados completos están en [deep_dive_k8_r20_v1.json](deep_dive_k8_r20_v1.json). El caso alternativo K=7, 20 km se preserva en [deep_dive_k7_r20_v1.json](deep_dive_k7_r20_v1.json); no se escogió porque cambia también K.

## Reproducción

Desde la raíz del proyecto:

```powershell
python -X utf8 data/scripts/verify_case.py
python -m pytest backend/tests -q --basetemp=backend/.pytest_tmp
python -X utf8 docs/analisis_experimental/sensitivity_v1.py
python -X utf8 docs/analisis_experimental/deep_dive_v1.py 8 20
pnpm --dir frontend typecheck
pnpm --dir frontend build
```

El análisis MILP usa NumPy y SciPy **solo en el script exploratorio**; no son dependencias del backend o frontend. El script de sensibilidad necesita las dependencias del backend. Ambos scripts escriben resultados versionados en esta carpeta. Sus tiempos variarán al repetirlos, pero las semillas, fitness, ubicaciones y evaluaciones deben mantenerse. La interfaz fue contrastada contra la respuesta JSON de `POST /api/v1/experiments/four-runs` en K=8, 20 km; la [captura QA](../../design/review/experiments-k8-r20-qa.png) es evidencia de presentación, no un resultado académico final.

## Pendiente antes de cerrar el informe del curso

Fijar formalmente K=8 y radio=20 km, archivar las cuatro respuestas finales del backend junto con semilla, hash y fecha, registrar entorno/versión, y decidir si se incluirá una evaluación estadística de varias semillas. Separar siempre cobertura geométrica de visibilidad, detección e incendios evitados.
