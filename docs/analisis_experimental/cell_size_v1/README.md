# Sensibilidad al tamaño de celda — análisis independiente v1

Se regeneraron escenarios **derivados y versionados** a partir de la misma instantánea MINAM de 559 registros, usando la regla de cuadrícula y la selección determinista de 60 candidatas del caso original. Se mantuvieron `K=8`, radio geométrico `20 km`, semilla `42` y configuración base del AG. El archivo final de cuatro corridas con celdas de 10 km no se modificó.

| Celda | Objetivos | AG base | Voraz | Aleatorio (50) | Registros dentro del radio del AG |
|---:|---:|---:|---:|---:|---:|
| 5 km | 284 | 213 (75,0 %) | 210 (73,9 %) | 172 (60,6 %) | 432/559 (77,3 %) |
| 7,5 km | 179 | 127 (70,9 %) | 129 (72,1 %) | 106 (59,2 %) | 420/559 (75,1 %) |
| 10 km | 129 | 96 (74,4 %) | 96 (74,4 %) | 74 (57,4 %) | 422/559 (75,5 %) |
| 12,5 km | 90 | 64 (71,1 %) | 64 (71,1 %) | 52 (57,8 %) | 412/559 (73,7 %) |
| 15 km | 76 | 53 (69,7 %) | 54 (71,1 %) | 41 (53,9 %) | 387/559 (69,2 %) |

Cada escala **regenera tanto objetivos como candidatas**. La cantidad absoluta de celdas cubiertas no tiene el mismo denominador entre filas. El porcentaje de registros históricos dentro de 20 km de los sitios elegidos utiliza el mismo conjunto de 559 coordenadas como diagnóstico adicional; **no forma parte del fitness**, no verifica visibilidad y no equivale a incendios detectados o evitados. Una ganancia en esa columna no implica que el AG sea mejor en su propio objetivo.

Para reproducir desde la raíz:

```powershell
python -X utf8 docs/analisis_experimental/cell_size_v1/reproduce.py verify
```

El [script](reproduce.py) verifica la instantánea fuente, la regla de derivación, los 559 identificadores asignados una sola vez, el caso original de 10 km, los [resultados](results.json), los cinco [escenarios derivados](scenarios/) y la [figura](sensitivity.png) mediante los SHA-256 del [manifiesto](manifest.json). `write` crea una versión nueva solo si aún no existe; no sobrescribe el archivo actual. La cuadrícula utiliza una proyección aproximada con latitud de referencia −6° y no representa polígonos de visibilidad.
