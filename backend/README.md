# Fase 2 — contrato y cobertura geométrica

El backend aún no publica HTTP ni ejecuta un algoritmo genético. Esta fase proporciona el **mismo modelo `Scenario`** para un caso precargado y uno manual, y evalúa un cromosoma binario factible sobre una matriz de cobertura determinista.

```powershell
python -m pip install -r backend/requirements-dev.txt
python -m pytest backend/tests -q --basetemp=backend/.pytest_tmp
```

Ejemplo de uso desde la raíz del proyecto:

```python
from backend.domain import load_preloaded_scenario, manual_scenario
from backend.coverage import build_coverage_matrix, evaluate_chromosome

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

`TargetCell.weight` está fijado en **1** durante la versión inicial. `fitness` expresa **celdas distintas**, `radius_km` es un supuesto experimental y `distances_km` contiene distancia geográfica aproximada por haversine. La matriz comprueba IDs, posiciones y radio antes de evaluar para evitar resultados con datos obsoletos. Un cromosoma con longitud incorrecta, valores distintos de 0/1 o cardinalidad diferente de `K` se rechaza; la reparación corresponde a la fase 3.
