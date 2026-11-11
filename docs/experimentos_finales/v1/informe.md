# Cuatro corridas académicas definitivas — Vigía Forestal

**Experimento:** `amazonas_2024_k8_r20_final_v1`  
**Estado:** ejecutado, archivado y reproducido. La respuesta completa de FastAPI está en [api_response.json](api_response.json); el [manifiesto](manifest.json) fija SHA-256 de configuración, script, resultados y figuras. No se alteraron los datos, el fitness, los operadores ni la reparación.

## Escenario y método congelados

Se empleó el caso derivado de los 559 registros históricos MINAM Amazonas 2024, con **129 celdas objetivo distintas** y **60 sitios candidatos hipotéticos**. Se seleccionan exactamente **K=8** sitios con radio geométrico experimental **20 km**. El fitness es el número de celdas distintas dentro del radio de al menos un sitio seleccionado. No se pondera por número de reportes ni se calcula visibilidad o detección real.

Los hashes, parámetros y cuatro configuraciones completas están en [config.json](config.json). El SHA-256 del escenario procesado congelado es `bbb5026389c5d0ee5f32f7b550df5a202dc13a236f9851678667a6a1f54f705a`; el hash canónico de **este escenario con radio 20 km** devuelto por la API es `4b42d68305266b260a7082889f08f6ec6847a9e0b828c0c847dd119034ed8a25`. El manifiesto de la instantánea fuente tiene SHA-256 `608ed5ab493960f76b98dfb5a5cb4905b9bbd1bdb0988e4dfc83da8e7ff4087c`.

El AG utiliza selección por torneo de 3, cruzamiento de un punto con probabilidad 0,8, mutación bit-flip por gen, reparación aleatoria uniforme hasta exactamente 8 unos y elitismo de 2. Las cuatro corridas principales usan semilla **42**. Solo varían población, generaciones o mutación según la tabla.

## Resultados de las cuatro corridas

| Corrida | Población | Generaciones | Mutación | Fitness | Cobertura | Primera gen. | Primera evaluación exacta | Evaluaciones totales | Tiempo archivado |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 · base | 50 | 100 | 0,02 | 96 | 74,42 % | 46 | 2326 | 5050 | 0,128 s |
| 2 · más población | 100 | 100 | 0,02 | **97** | **75,19 %** | 22 | 2232 | 10 100 | 0,256 s |
| 3 · más mutación | 50 | 100 | 0,05 | 94 | 72,87 % | 63 | 3187 | 5050 | 0,129 s |
| 4 · más generaciones | 50 | 300 | 0,02 | 96 | 74,42 % | 46 | 2326 | 15 050 | 0,375 s |

Los tiempos son mediciones de esta máquina y no son invariantes al repetir. El total de evaluaciones sí lo determina la configuración. La **primera evaluación exacta** se obtuvo reproduciendo la misma secuencia de generación y puntuación, y cotejando población, mejor fitness, promedio, evaluaciones y cromosoma final con la respuesta del backend en todas las generaciones. La API solo expone el total al cierre de cada generación; las posiciones exactas aparecen como instrumentación adicional en [four_runs.json](four_runs.json).

Los sitios seleccionados se conservan completos, junto con los cromosomas de 60 bits y las curvas de mejor fitness y promedio, en [four_runs.json](four_runs.json). Las corridas 1 y 4 eligieron exactamente los mismos ocho sitios: `S004, S023, S030, S034, S037, S039, S043, S056`. La corrida 2 encontró 97 celdas con `S033, S034, S037, S043, S047, S050, S051, S056`. La 3 cubrió 94 con `S015, S033, S034, S037, S043, S047, S050, S056`. El empate en fitness de las corridas 1 y 4 también es empate en cromosoma, pero no implica que toda solución de 96 tenga esos mismos sitios.

![Convergencia por generación](figures/convergencia_generaciones.png)

![Convergencia por evaluaciones](figures/convergencia_evaluaciones.png)

En las figuras, la línea continua indica el mejor fitness acumulado y la discontinua el promedio de la población. Las curvas continuas 1 y 4 se superponen durante las primeras 100 generaciones, porque comparten semilla y parámetros hasta ese punto. Las generaciones adicionales de la 4 no mejoraron su solución.

## Referencias y certificado exacto

La mejor de **50 selecciones aleatorias factibles** con semilla 42 cubrió **74** celdas. La heurística voraz de ganancia marginal cubrió **96**. Sus cromosomas, sitios, evaluaciones y tiempos están en [baselines_exact.json](baselines_exact.json). Las 50 evaluaciones aleatorias son soluciones completas; las 452 evaluaciones informadas por el voraz son ganancias marginales por candidato y no son una unidad de costo directamente comparable con las del AG.

Para el óptimo, un modelo de programación lineal entera binaria maximiza `Σᵢ yᵢ`, con `yᵢ ≤ Σⱼ aᵢⱼ xⱼ`, `Σⱼ xⱼ = 8` y `x,y ∈ {0,1}`. `aᵢⱼ` procede de la **misma matriz de cobertura** del backend. SciPy/HiGHS terminó con estado óptimo, brecha MIP **0**, objetivo primal **−97** y cota dual **−97** en la formulación de minimización. El cromosoma certificado se reevaluó con `evaluate_chromosome` y cubre **97** celdas. Ninguna corrida ni referencia supera 97. La API devuelve `exact: null` para este tamaño porque su propio método exhaustivo limita el número de combinaciones; la prueba MILP es un certificado adicional de este archivo, no una prestación de la API.

## Evaluación complementaria con 20 semillas

Se ejecutaron por separado las semillas **0–19**, manteniendo cada configuración fija. Ninguna de estas 80 ejecuciones reemplaza las cuatro principales con semilla 42. La desviación estándar es **muestral** (`n−1`). La media de evaluaciones hasta el óptimo usa solo las ejecuciones que lo alcanzaron; las demás quedan como `null` en [multiseed.json](multiseed.json).

| Configuración | Media fitness | Desv. estándar | Peor–mejor | Óptimo 97 alcanzado | Media evaluaciones hasta 97, solo éxitos |
|---:|---:|---:|---:|---:|---:|
| 1 | 95,60 | 0,88 | 93–97 | 2/20 (10 %) | 4863 |
| 2 | 96,45 | 0,83 | 94–97 | 12/20 (60 %) | 4648 |
| 3 | 94,20 | 2,17 | 87–97 | 1/20 (5 %) | 2787 |
| 4 | 96,25 | 0,64 | 95–97 | 7/20 (35 %) | 8460 |

![Distribución exploratoria del fitness en 20 semillas](figures/multisemilla_fitness.png)

En estas semillas, aumentar la población coincidió con más aciertos del óptimo, pero también duplicó las evaluaciones totales frente a la base. La configuración de mayor mutación rindió peor en esta muestra; su menor media condicional de evaluaciones al óptimo proviene de **un único éxito** y no debe interpretarse como ventaja de rapidez. No se diseñó una prueba estadística confirmatoria ni se controló el mismo presupuesto de evaluaciones entre configuraciones. La elección del escenario K=8, 20 km se hizo por un criterio estructural previo a estas corridas, documentado en el [diagnóstico exploratorio](../../analisis_experimental/diagnostico_v1.md).

## Reproducción y límites

Con dependencias de `backend/requirements-dev.txt`, NumPy, SciPy y Matplotlib instaladas, desde la raíz del proyecto:

```powershell
python -X utf8 data/scripts/verify_case.py
python -X utf8 docs/experimentos_finales/v1/reproduce.py verify
python -m pytest backend/tests -q --basetemp=backend/.pytest_tmp
```

`verify` comprueba los SHA-256 del manifiesto, vuelve a llamar la API, repite las cuatro corridas y las 80 adicionales, verifica todos los historiales y cromosomas salvo los tiempos variables, vuelve a certificar el óptimo y regenera las tres figuras en una carpeta temporal para comparar sus hashes. `write` se utilizó una sola vez para crear este archivo y **rechaza sobrescribirlo**. La reproducción de tablas y figuras está en [reproduce.py](reproduce.py); los PNG originales quedan sellados en el manifiesto.

El resultado se limita a cobertura de **celdas históricas derivadas**, sitios **hipotéticos** y un radio **experimental**. No mide visibilidad topográfica, acceso, capacidad de vigilancia, probabilidad de detectar incendios, emisiones evitadas ni reducción de riesgo. Una mejora de una celda frente al voraz en la corrida 2 es real para este escenario y semilla, pero no prueba que el AG sea siempre mejor. La sensibilidad al tamaño de celda sigue fuera de este cierre de corridas y requeriría una nueva versión de los datos derivados.
