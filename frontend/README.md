# Frontend — Vigía Forestal

Interfaz académica para explorar la cobertura **geométrica** de sectores históricos de Amazonas y ejecutar el algoritmo genético del backend. React, TypeScript, Vite, Tailwind CSS, React-Leaflet, Plotly y Lucide React. El tema Forest Dark está centralizado en `src/index.css`; las capturas de `design/references/` solo orientan la composición.

## Ejecución

Desde la raíz del proyecto, inicia FastAPI:

```powershell
python -m pip install -r backend/requirements-dev.txt
python -m uvicorn backend.api:app --host 127.0.0.1 --port 8000
```

En otra terminal:

```powershell
cd frontend
pnpm install --frozen-lockfile
pnpm dev
```

Abre `http://127.0.0.1:5173/`. Vite redirige `/api` y `/health` al puerto 8000. `pnpm typecheck` comprueba TypeScript y `pnpm build` crea el paquete en `dist/`. Se utiliza `pnpm-lock.yaml` como único lockfile y `packageManager` fija pnpm 11.8.0. `pnpm-workspace.yaml` exige una antigüedad mínima de 24 horas para nuevas resoluciones y bloquea el script de instalación no necesario de `es5-ext`. El mapa usa [teselas estándar de OpenStreetMap](https://operations.osmfoundation.org/policies/tiles/) sin credenciales y con atribución visible; requieren internet. No se precargan teselas fuera de la vista actual. Si fallan, los puntos permanecen visibles sobre un plano oscuro y se ofrece reintentar.

## Pantallas

| Vista | Función |
|---|---|
| Panel general | Mapa con capas observadas, derivadas y experimentales; métricas, resultado y convergencia. |
| Escenario | Caso precargado Amazonas 2024 o escenario manual; edición, CSV, validación, K y radio. |
| Optimización | Parámetros del AG, ejecución, cromosoma y curva real. |
| Comparación | AG, aleatorio, voraz y exacto cuando el backend lo calcula. |
| Grafo bipartito | Aristas de la matriz de cobertura; para casos densos se prioriza el mapa. |
| Cuatro corridas | Parámetros fijos del curso, tabla y curvas de las cuatro ejecuciones reales. |
| Historial | Hasta 20 respuestas reales en `localStorage`, con descarga JSON. |

## Flujo principal para la exposición

1. Abre **Panel general**. El mapa y el panel derecho se muestran juntos. El caso precargado Amazonas 2024 se carga al conectar con FastAPI; todavía no hay resultados de optimización.
2. Si usarás datos propios, pulsa **Editar origen, sectores y candidatos**. El panel lateral permite cambiar al modo manual, agregar o importar sectores objetivo y sitios candidatos (`id`, latitud y longitud), y aplicar el escenario validado. Regresas al mapa automáticamente.
3. En **Parámetros de esta corrida**, indica cuántos sitios elegir (`K`), el radio geométrico experimental en kilómetros, la población, generaciones, mutación y semilla. Cruzamiento, torneo y elitismo están en **Más ajustes del AG**. Los cambios pendientes se indican hasta ejecutar otra vez.
4. Pulsa **Ejecutar y actualizar mapa**. Permaneces en el Panel general; se actualizan los sitios seleccionados, las celdas cubiertas, el porcentaje, el fitness y la curva de convergencia. Puedes volver a ejecutar con otros parámetros desde el mismo lugar.
5. Usa **Comparación** para contrastar AG, aleatorio, voraz y exacto cuando exista; **Grafo bipartito** para mostrar las relaciones de cobertura en un caso pequeño; **Cuatro corridas** para el experimento controlado; **Historial** para recuperar las respuestas guardadas en este navegador.

La página de **Escenario** conserva el editor completo y **Optimización** conserva la explicación del cromosoma y operadores. Ambas son vistas de detalle; el recorrido básico se hace en Panel general. Ejecutar desde Optimización devuelve al mapa con el resultado. El fitness cuenta celdas objetivo **distintas** cubiertas por exactamente `K` sitios, sin contar una celda dos veces. Ni el radio ni el porcentaje prueban visibilidad física o detección de incendios.

En **Cuatro corridas** se muestran cobertura, diferencia entre configuraciones, evaluaciones, convergencia por generación o por evaluaciones, promedio opcional, primera generación del mejor fitness y sitios elegidos. La interpretación se construye con la respuesta real del backend. El análisis exploratorio que motiva una configuración menos saturada está en [`docs/analisis_experimental/diagnostico_v1.md`](../docs/analisis_experimental/diagnostico_v1.md); el [archivo académico definitivo](../docs/experimentos_finales/v1/informe.md) conserva por separado la configuración K=8, radio 20 km y sus resultados.

## Contrato y datos

El cliente tipado en `src/services/api.ts` llama a `GET /health`, `GET /api/v1/datasets`, `GET /api/v1/datasets/records`, `POST /api/v1/scenarios/preview`, `POST /api/v1/scenarios/graph`, `POST /api/v1/optimize` y `POST /api/v1/experiments/four-runs`. La cobertura y las aristas siempre las calcula FastAPI; el frontend no vuelve a calcular distancias. Los registros históricos son observaciones MINAM; las celdas son derivadas y los candidatos y el radio son experimentales.

El CSV manual se importa por tabla. Columnas: `id,latitude,longitude` o `id,latitud,longitud`, en grados WGS84. Se validan rangos, IDs, duplicados y `K ≤ candidatos` antes de llamar al backend. La validación definitiva reside en Pydantic. Ambos modos terminan en el mismo contrato `ScenarioInput`.

El resultado se exporta en JSON con trazabilidad y en CSV con los sitios elegidos. El historial local conserva la respuesta completa, incluida la semilla y los hashes del escenario. No se fabrican resultados para estados vacíos. Un círculo de radio representa distancia experimental, **no** visibilidad, detección ni incendios evitados.

## Organización

- `components/`: disposición, avisos y gráfica de convergencia.
- `features/maps/`: capas geográficas y controles.
- `features/scenarios/`: formularios y CSV.
- `pages/`: vistas funcionales.
- `services/`: cliente HTTP desacoplado.
- `types/` y `utils/`: contratos, validación e importación/exportación.

La revisión visual se realizó con Chrome headless sobre los servidores locales. El navegador integrado no alcanzaba `127.0.0.1:5173`, por lo que se utilizó Playwright con el Chrome instalado en el equipo.

## Revisión visual y funcional

El rediseño de noviembre de 2026 se inspeccionó con Chrome headless a 1440 × 900 y 1024 × 768. Las capturas y decisiones están en [`design/DESIGN.md`](../design/DESIGN.md). La prueba funcional recorrió navegación, capas, importación CSV, validación manual, optimización, comparación, grafo, cuatro corridas con un caso manual de prueba e historial; esos resultados de prueba no son los experimentos finales del curso.

Para reproducir las capturas en Windows con Chrome y Python instalados, instala Playwright temporalmente dentro del proyecto: `python -m pip install --target .visual-qa-tools playwright`. Luego, desde la raíz, ejecuta `./frontend/scripts/capture.ps1 -Output design/review/nueva-captura.png -Width 1440 -Height 900`. Para la prueba funcional usa `./frontend/scripts/capture.ps1 -Output design/review/smoke-unused.png -Smoke`. El script inicia y detiene FastAPI y Vite automáticamente.
