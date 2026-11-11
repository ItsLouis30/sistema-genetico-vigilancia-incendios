# Guía de ejecución y demostración — Vigía Forestal

Esta guía prepara el **sistema** para evaluación. No sustituye el informe final del curso.

## Preparación local

Desde la raíz del proyecto, con Python 3.12+ y pnpm disponibles:

```powershell
python -m pip install -r backend/requirements-dev.txt
cd frontend
pnpm install --frozen-lockfile
pnpm typecheck
pnpm build
cd ..
python -m pytest backend/tests -q --basetemp=backend/.pytest_tmp
python -X utf8 data/scripts/verify_case.py
python -X utf8 docs/analisis_experimental/cell_size_v1/reproduce.py verify
python -X utf8 docs/experimentos_finales/v1/reproduce.py verify
```

Para la verificación completa de los experimentos se necesitan además **NumPy, SciPy y Matplotlib**, usados solo por los scripts de análisis y figuras. El backend funcional no depende de ellos. `verify` no sobrescribe los archivos congelados.

Abre dos terminales desde la raíz:

```powershell
python -m uvicorn backend.api:app --host 127.0.0.1 --port 8000
```

```powershell
cd frontend
pnpm dev
```

Visita `http://127.0.0.1:5173/`. La API responde en `http://127.0.0.1:8000/health` y su documentación está en `/docs`. La optimización funciona sin internet; el mapa base OpenStreetMap requiere conexión. Si fallan las teselas, los puntos permanecen visibles en un fondo oscuro y aparece la opción de reintentar.

## Recorrido sugerido (5–7 minutos)

1. **Panel general:** muestra los 559 registros MINAM observados, 129 celdas derivadas y 60 candidatos hipotéticos del caso precargado. Activa/desactiva capas y explica la leyenda. No presentes los 559 registros como 559 incendios independientes.
2. **Escenario académico:** conserva `K=8` y cambia el radio de **35 a 20 km** en el panel derecho. Mantén población 50, generaciones 100, mutación 0,02 y semilla 42. Pulsa **Ejecutar y actualizar mapa**. La configuración base debe obtener **96/129 celdas**, aunque el tiempo variará.
3. **Mapa y convergencia:** señala los ocho sitios elegidos, las celdas cubiertas/no cubiertas, el porcentaje y la curva. El fitness cuenta cada celda una sola vez. El radio significa distancia geodésica experimental, no visibilidad ni detección.
4. **Cuatro corridas:** entra en la vista correspondiente y ejecuta. Con el escenario activo `K=8, 20 km`, los fitness reproducibles son **96, 97, 94, 96**. Compara por generaciones y por evaluaciones, muestra la primera generación y los sitios seleccionados. Explica que la cuarta gastó más evaluaciones sin mejorar la primera.
5. **Comparación:** el voraz alcanza **96** y la mejor de 50 selecciones aleatorias con semilla 42 alcanza **74**. La [certificación MILP separada](experimentos_finales/v1/informe.md) establece óptimo **97**; el endpoint no devuelve exacto para 60 candidatas y K=8 porque su enumerador tiene un límite de tamaño.
6. **Grafo bipartito:** para mostrar aristas, usa un escenario manual pequeño. En el caso completo la vista informa que hay demasiadas aristas y prioriza el mapa. Los dos modos utilizan el mismo fitness y backend.
7. **Historial:** muestra que la respuesta guarda parámetros, semilla y traza del escenario. El historial del navegador es para consulta local; el archivo académico definitivo está versionado en `docs/experimentos_finales/v1/`.

## Si se solicita una prueba manual breve

En **Editar origen, sectores y candidatos**, elige **Entrada manual**. Introduce dos objetivos y dos candidatas con IDs distintos y coordenadas WGS84 válidas, por ejemplo `T1 (-6.00,-78.00)`, `T2 (-6.50,-78.20)`, `S1 (-6.01,-78.01)` y `S2 (-6.51,-78.21)`. Con `K=1` y radio 35 km, ejecuta y observa una cobertura de **1/2**; con `K=2`, debe ser **2/2**. Son datos didácticos, no registros de MINAM. También puedes importar objetivos o candidatos mediante CSV con columnas `id,latitude,longitude`.

## Comprobaciones y límites al exponer

- El cromosoma tiene 60 bits en el caso precargado y exactamente 8 activos en el experimento final.
- Los operadores son torneo, cruce de un punto, mutación bit-flip, reparación aleatoria de cardinalidad y elitismo.
- Las cuatro corridas principales usan semilla 42; las **20 semillas adicionales por configuración** están archivadas aparte y no sustituyen las cuatro requeridas.
- Una corrida del AG alcanzó el óptimo certificado, dos igualaron al voraz y una quedó por debajo. No afirmes superioridad universal ni estadística.
- Las ubicaciones candidatas son puntos experimentales derivados de celdas históricas; no se verificó terreno, acceso ni infraestructura.
- No se modelan topografía, visibilidad, tiempo de detección, incendios evitados ni reducción del riesgo. La contribución al ODS 13 es un **ejercicio de planificación espacial reproducible**, no un impacto climático medido.

La [sensibilidad al tamaño de celda](analisis_experimental/cell_size_v1/README.md) es independiente: cambia los objetivos y candidatos derivados y no modifica el archivo final de cuatro corridas.

## Ficha breve para comparar con otro proyecto

| Criterio | Evidencia de Vigía Forestal |
|---|---|
| Decisión optimizada | Elegir exactamente 8 de 60 sitios hipotéticos para cubrir el máximo de 129 celdas distintas con radio de 20 km. |
| Datos y procedencia | 559 registros MINAM congelados con SHA-256; 129 celdas y 60 candidatas derivadas mediante reglas reproducibles. |
| Resultado académico principal | Fitness 96, 97, 94 y 96; óptimo certificado 97; voraz 96 y mejor de 50 aleatorias 74. |
| Estabilidad exploratoria | 20 semillas por configuración, con medias, dispersión y frecuencia de alcanzar el óptimo archivadas aparte. |
| Reproducibilidad | Configuración, respuesta API, cromosomas, curvas, certificado MILP, hashes y scripts `verify`. |
| Prototipo demostrable | Dos modos de entrada, mapa, convergencia, comparación, grafo, cuatro corridas, exportación e historial local. |
| Límite científico | Cobertura geométrica de antecedentes; sin terreno, línea de visión, detección ni impacto climático medido. |

Al comparar, usa los **mismos criterios** para el otro proyecto: calidad de datos, claridad del fitness, solución de referencia, costo computacional, reproducibilidad, facilidad de demostrarlo y límites del resultado. No compares únicamente el porcentaje de fitness si los proyectos optimizan unidades diferentes.
