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

Abre `http://127.0.0.1:5173/`. Vite redirige `/api` y `/health` al puerto 8000. `pnpm typecheck` comprueba TypeScript y `pnpm build` crea el paquete en `dist/`. Se utiliza `pnpm-lock.yaml` como único lockfile y `packageManager` fija pnpm 11.8.0. `pnpm-workspace.yaml` exige una antigüedad mínima de 24 horas para nuevas resoluciones y bloquea el script de instalación no necesario de `es5-ext`. Las teselas cartográficas CARTO/OSM requieren internet; el cálculo del AG y los datos congelados son locales. Si falla el mapa base, la interfaz lo indica.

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

La prueba de navegador en este entorno quedó limitada porque el navegador integrado no alcanzó `127.0.0.1:5173`. `pnpm typecheck`, `pnpm build` y la suite del backend sí se ejecutaron; revisar visualmente desktop y tablet en un navegador local sigue siendo una verificación pendiente.
