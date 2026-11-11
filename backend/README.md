# Backend — datos, cobertura, optimización y API HTTP

Los dos modos producen el **mismo modelo `Scenario`**; una matriz determinista alimenta el algoritmo genético y tres métodos de referencia. FastAPI expone estas operaciones para un cliente local.

## Organización del código

| Carpeta o archivo | Responsabilidad |
|---|---|
| `core/domain.py` | Modelos Pydantic y carga validada del escenario congelado. |
| `core/coverage.py` | Distancia haversine, matriz y fitness sin doble conteo. |
| `core/optimization.py` | AG, operadores, reparación, historial y tres referencias. |
| `core/graph.py` | Grafo bipartito NetworkX derivado de la matriz, con verificación de equivalencia. |
| `api/schemas.py` | Contratos de solicitudes, respuestas y advertencia de interpretación. |
| `api/scenarios.py` | Normalización de ambos modos y trazabilidad de manifiestos y hashes. |
| `api/app.py` y `api/__init__.py` | FastAPI, CORS, siete rutas y entrada pública `backend.api:app`. |
| `tests/` | Pruebas de dominio, cobertura, optimización y API; importan directamente desde `core/` y `api/`. |
| `visualization/` | Figura bipartita didáctica solo para casos pequeños y un ejemplo sintético reproducible. |

Las dependencias van de `api/` hacia `core/`; el motor no importa FastAPI. Los tres módulos reexportadores de la raíz se eliminaron: las pruebas y los ejemplos usan directamente `backend.core`. La entrada de Uvicorn sigue siendo `backend.api:app` mediante `api/__init__.py`.

El [grafo bipartito](../docs/grafo_bipartito.md) es una vista de `CoverageMatrix`, no un segundo cálculo del fitness. `build_coverage_graph(matrix)` crea sitios y celdas como conjuntos disjuntos y una arista por cada entrada verdadera de `a_ij`; `verify_graph_matches_matrix` revisa la equivalencia. Para un ejemplo visual pequeño: `python -m backend.visualization.demo`. El escenario completo se representa preferentemente en el mapa del frontend.

```powershell
python -m pip install -r backend/requirements-dev.txt
python -m pytest backend/tests -q --basetemp=backend/.pytest_tmp
python -m uvicorn backend.api:app --reload --host 127.0.0.1 --port 8000
```

La documentación interactiva estará en `http://127.0.0.1:8000/docs`. CORS permite el frontend local en el puerto 5173. La API no usa servicios externos durante la ejecución.

| Método y ruta | Entrada | Salida principal |
|---|---|---|
| `GET /health` | Ninguna | Estado del servicio. |
| `GET /api/v1/datasets` | Ninguna | Manifiesto, procedencia, hashes, tamaño y parámetros del caso precargado. |
| `GET /api/v1/datasets/records` | Ninguna | Coordenadas de registros MINAM del archivo congelado, verificadas contra SHA-256. |
| `POST /api/v1/scenarios/preview` | `ScenarioInput` | Escenario normalizado, trazabilidad y resumen de matriz; no devuelve la matriz completa. |
| `POST /api/v1/scenarios/graph` | `ScenarioInput` | Nodos y aristas derivados de la matriz para escenarios pequeños; resumen de tamaño para escenarios densos. |
| `POST /api/v1/optimize` | `OptimizeRequest` | AG, aleatorio, voraz y exacto cuando hay a lo sumo 100 000 combinaciones. |
| `POST /api/v1/experiments/four-runs` | `FourRunsRequest` | Las cuatro configuraciones fijas del plan, más referencias; el endpoint calcula y el [script académico](../docs/experimentos_finales/v1/reproduce.py) archiva su respuesta. |

Ejemplo mínimo de cuerpo para `POST /api/v1/optimize`:

```json
{
  "scenario": {"mode": "preloaded", "k": 8, "radius_km": 35.0},
  "ga": {"population_size": 50, "generations": 100, "mutation_probability": 0.02, "seed": 42},
  "random_samples": 50
}
```

Para `mode: "manual"`, `scenario` debe contener `targets` y `candidate_sites` (cada uno con `id`, `latitude`, `longitude`), además de `k` y `radius_km`. Los campos adicionales de las celdas y candidatas permiten conservar procedencia, pero sus `data_kind` deben ser `manual`. El caso precargado no acepta listas enviadas por el usuario; solo admite cambiar `k` o el radio experimental. Todos los valores erróneos reciben HTTP 422. Un archivo precargado ausente o con hash incoherente devuelve HTTP 503.

Cada respuesta de preview y optimización incluye `scenario_sha256`, que identifica el escenario **normalizado**, y hashes del caso congelado cuando se usa `preloaded`. `fitness` mide celdas históricas distintas cubiertas geométricamente. Las coordenadas de los sitios seleccionados se obtienen de `scenario.candidate_sites` usando `coverage.selected_site_ids`. Los tiempos son mediciones locales de cada ejecución, no parte determinista de la semilla.

Ejemplo de uso desde la raíz del proyecto:

```python
from backend.core.domain import load_preloaded_scenario, manual_scenario
from backend.core.coverage import build_coverage_matrix, evaluate_chromosome

preloaded = load_preloaded_scenario()  # verifica SHA-256 del escenario procesado
manual = manual_scenario(
    targets=[{"id": "T1", "latitude": -6.0, "longitude": -78.0}],
    candidate_sites=[{"id": "S1", "latitude": -6.1, "longitude": -78.1}],
    k=1,
    radius_km=35.0,
)
matrix = build_coverage_matrix(manual)
result = evaluate_chromosome(manual, matrix, [1])
print(result.model_dump())
```

`TargetCell.weight` está fijado en **1** durante la versión inicial. `fitness` expresa **celdas distintas**, `radius_km` es un supuesto experimental y `distances_km` contiene distancia geográfica aproximada por haversine. La matriz comprueba IDs, posiciones y radio antes de evaluar para evitar resultados con datos obsoletos. Un cromosoma con longitud incorrecta, valores distintos de 0/1 o cardinalidad diferente de `K` se rechaza; el optimizador aplica la reparación.

## Optimización y referencias

```python
from backend.core.coverage import build_coverage_matrix
from backend.core.domain import GAConfig, load_preloaded_scenario
from backend.core.optimization import genetic_optimize, greedy_baseline, random_baseline

scenario = load_preloaded_scenario()
matrix = build_coverage_matrix(scenario)
config = GAConfig(population_size=50, generations=100, seed=42)
ag = genetic_optimize(scenario, matrix, config)
random_reference = random_baseline(scenario, matrix, samples=50, seed=42)
greedy_reference = greedy_baseline(scenario, matrix)
print(ag.coverage.fitness, ag.coverage.coverage_percentage, ag.evaluations)
```

`exhaustive_baseline` enumera el óptimo únicamente si `C(M,K) <= max_combinations` (100 000 por defecto); rechaza el escenario completo de 60 candidatas y `K=8`. La referencia voraz elige la mayor **ganancia marginal** en cada paso y desempata por orden de sitio. La aleatoria devuelve la mejor de `samples` selecciones factibles; el AG puede empatar o quedar por debajo de ellas.

`OptimizationResult` incluye cromosoma, cobertura, semilla, configuración, evaluaciones, segundos y, para el AG, historial desde la generación 0. `GenerationRecord.best_fitness` es el mejor valor acumulado y `mean_fitness` es la media de la población de esa generación. El tiempo depende del equipo y no será idéntico entre repeticiones. En AG, aleatorio y exacto, cada evaluación corresponde a una solución completa; en voraz se cuenta cada **ganancia marginal** examinada, una unidad de trabajo distinta que no debe compararse como si fuera una evaluación completa.

La población inicial es aleatoria y factible. Torneo de tamaño 3, cruce de un punto, mutación bit-flip y reparación aleatoria conservan exactamente `K` activos. Dos élites se copian intactas a la generación siguiente. La reparación puede deshacer cambios del cruce o la mutación. Muestrea uniformemente entre posiciones activas o inactivas elegibles; las pruebas de frecuencias sobre casos simétricos detectan una preferencia grosera por índice, pero no demuestran ausencia de sesgo en todas las distribuciones producidas por el AG. Las [cuatro corridas finales](../docs/experimentos_finales/v1/informe.md) utilizan este motor sin modificar operadores ni fitness. La selección por ruleta se considera una ampliación didáctica opcional, todavía no implementada.
