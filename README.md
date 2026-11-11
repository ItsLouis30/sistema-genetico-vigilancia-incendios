# Sistema inteligente basado en algoritmo genético para optimizar la cobertura geométrica de puntos de vigilancia exploratoria ante incendios forestales en Amazonas

Proyecto académico del curso **Sistemas Inteligentes**, Ingeniería de Sistemas, Universidad Nacional Mayor de San Marcos (UNMSM). Integrantes: **por completar**.

**Estado:** sistema y experimentos listos para evaluación comparativa: caso precargado, núcleo, API, frontend, [cuatro corridas académicas](docs/experimentos_finales/v1/informe.md) y [sensibilidad independiente del tamaño de celda](docs/analisis_experimental/cell_size_v1/README.md) reproducidos. La redacción del informe final del curso se deja pendiente por decisión del equipo.

## 1. Propósito y vínculo con el ODS 13

El proyecto estudia cómo elegir un número limitado de **puntos hipotéticos de vigilancia exploratoria** para cubrir geométricamente la mayor cantidad posible de sectores de Amazonas que registraron incendios forestales. Es un problema de **máxima cobertura con restricción de recursos**, adecuado para un cromosoma binario y un algoritmo genético (AG).

La [meta 13.1 del ODS 13](https://sdgs.un.org/goals/goal13) plantea fortalecer la resiliencia y la capacidad de adaptación frente a peligros relacionados con el clima. Los incendios forestales motivaron una [declaratoria de emergencia en Amazonas en 2024](https://www.gob.pe/institucion/presidencia/noticias/1024206-gobierno-declara-en-emergencia-regiones-de-amazonas-san-martin-y-ucayali-por-presencia-de-incendios-forestales), y [CENEPRED informó en 2026](https://www.gob.pe/institucion/cenepred/noticias/1415341-cenepred-realiza-verificacion-de-campo-para-validar-la-actualizacion-del-escenario-de-riesgo-por-incendios-forestales-en-amazonas) que seguía actualizando su escenario de riesgo regional. El prototipo aportará un **ejercicio reproducible de planificación espacial**, no una prueba de resiliencia conseguida.

### Qué significa la cobertura

Una celda se considera **cubierta geométricamente** si está dentro de un radio de análisis de al menos uno de los puntos seleccionados. El radio es un **parámetro experimental**, no el alcance validado de una torre, cámara o brigada. Un círculo en un mapa no demuestra línea de visión, detección de humo, acceso al sitio ni reducción efectiva de incendios. Un estudio de [ubicación de torres mediante visibilidad](https://doi.org/10.1007/s13753-022-00433-2) utiliza relieve, áreas visibles y accesibilidad; esas verificaciones quedan fuera de la primera versión.

## 2. Alcance de la primera versión

- **Región:** Amazonas, Perú.
- **Caso precargado v1:** registros históricos georreferenciados de incendios de 2024 obtenidos del [servicio ArcGIS de MINAM](https://geoservidorperu.minam.gob.pe/arcgis/rest/services/Servicios_GeoPERU/ServicioRHI_MINAM/MapServer/0). La [instantánea y auditoría reproducible](data/README.md) contienen **559 filas** agrupadas experimentalmente en **129 celdas de aproximadamente 10 km**.
- **Caso inicial para ensayos:** 60 sitios candidatos hipotéticos derivados de las celdas, elegir `K=8`, radio geométrico experimental `r=35 km`. El [diagnóstico de sensibilidad](docs/analisis_experimental/diagnostico_v1.md) encontró saturación y fijó **`K=8, r=20 km` para las corridas académicas**. Son parámetros experimentales, no valores oficiales.
- **Dos modos:** precargado (caso MINAM congelado) y manual (el usuario introduce objetivos y sitios candidatos con coordenadas).
- **Fuera del alcance v1:** predicción de incendios, índice meteorológico de peligro, detección real, instalación de torres, beneficio económico, hectáreas protegidas y decisiones operativas de respuesta.

La temperatura, humedad, precipitación y viento son pertinentes para estudiar condiciones favorables a incendios según [SENAMHI](https://idesep.senamhi.gob.pe/portalidesep/idesep_tema_especificos_vigilancia_incendios.jsp), pero **no son inputs necesarios para optimizar la cobertura geométrica**. Se incorporarán solo si se define y valida un modelo diferente; no se asignarán pesos climáticos arbitrarios.

Los dos modos usan el **mismo contrato interno**: listas `targets` y `candidate_sites`, parámetros `k` y `radius_km`, y un indicador `mode`. El [esquema del caso precargado](data/README.md#estructura-interna-compartida-por-ambos-modos) está congelado; el backend ya valida y convierte entradas manuales.

## 3. Entradas del usuario

| Panel | Entrada | Validación / significado |
|---|---|---|
| Datos | Elegir caso precargado o manual | El precargado muestra procedencia, fecha, versión y hash del archivo. |
| Datos manuales | Celdas o sectores objetivo: identificador, latitud y longitud | Coordenadas válidas y sin identificadores repetidos. No se presentan como registros de MINAM. |
| Datos manuales | Sitios candidatos: identificador, latitud y longitud | Se permite importar CSV o agregarlos en el mapa. Son ubicaciones propuestas por el usuario. |
| Escenario | Tamaño de celda, solo para generar el caso precargado | Valor positivo en km; por defecto experimental de 10 km. Cambiarlo obliga a regenerar objetivos y candidatas. |
| Escenario | Número de sitios `K` | Entero entre 1 y el número de candidatas. Por defecto experimental: 8. |
| Escenario | Radio geométrico `r` | Número positivo en km. Por defecto experimental: 35 km. La interfaz nunca lo llamará «radio de detección». |
| AG avanzado | Tamaño de población, generaciones, probabilidad de mutación, semilla | Rangos validados; el resto de operadores se mantiene fijo durante las cuatro corridas comparativas. |

En la versión mínima **todas las celdas tienen peso 1**. Se podrá evaluar un modelo ponderado después, con pesos etiquetados como parámetros experimentales y análisis de sensibilidad. Un número de reportes no se convierte automáticamente en riesgo futuro.

## 4. Salidas del sistema

1. **Solución seleccionada:** identificadores y coordenadas de los `K` sitios hipotéticos elegidos.
2. **Métrica principal:** número y porcentaje de **celdas históricas distintas cubiertas geométricamente**. Cada celda cuenta una sola vez aunque la alcancen varios sitios.
3. **Mapa interactivo:** antecedentes, celdas, candidatas, seleccionadas, círculos de análisis y celdas no cubiertas. La leyenda distinguirá datos observados, derivados y experimentales.
4. **Gráfico de convergencia:** mejor fitness por generación; opcionalmente media de la población.
5. **Comparación:** AG frente a soluciones aleatorias factibles y heurística voraz marginal; solución exacta en casos pequeños.
6. **Trazabilidad:** semilla, parámetros, versión/hash de datos, tiempo, cantidad de evaluaciones y método de reparación. Exportación JSON/CSV de resultados y configuración.

El sistema no mostrará métricas llamadas «incendios evitados», «personas protegidas» ni «reducción del riesgo», porque su fitness no calcula esos efectos.

## 5. Modelo matemático

Sean `I` las celdas objetivo y `J` los sitios candidatos. El gen binario `xⱼ=1` indica que se selecciona el sitio `j`; `aᵢⱼ=1` indica que la distancia geodésica de `j` a la celda `i` es menor o igual al radio experimental `r`. La variable `yᵢ=1` indica que la celda `i` queda cubierta por **al menos un** sitio.

```text
maximizar  F(x) = Σᵢ yᵢ                 [celdas distintas]
sujeto a  yᵢ ≤ Σⱼ aᵢⱼ xⱼ              para toda celda i
           Σⱼ xⱼ = K
           xⱼ, yᵢ ∈ {0, 1}
```

Para calcular el fitness directamente, `yᵢ = min(1, Σⱼ aᵢⱼ xⱼ)`. La distancia entre coordenadas geográficas se calculará con haversine o una librería geodésica equivalente. Las celdas históricas son **objetivos de cobertura**, no incendios futuros pronosticados.

### Diseño del algoritmo genético

| Componente | Decisión inicial |
|---|---|
| Cromosoma | Vector binario de longitud `M`, un bit por sitio candidato. |
| Población inicial | Subconjuntos aleatorios factibles con exactamente `K` bits activos. |
| Selección | Torneo de tamaño 3. |
| Cruzamiento | De un punto; los hijos se reparan antes de evaluarse. |
| Mutación | Bit-flip independiente por gen, con la probabilidad indicada en cada corrida; después se repara la cardinalidad. |
| Reparación | Restaurar exactamente `K` activos eligiendo qué bits añadir o quitar con el generador aleatorio de la corrida. Así no se introduce una decisión voraz oculta; se comprueba factibilidad después de reparar. |
| Elitismo | Conservar los 2 mejores cromosomas sin cruzarlos, mutarlos ni repararlos de nuevo. |
| Parada | Número máximo de generaciones y registro opcional de estancamiento. |

La reparación es necesaria por la restricción de cardinalidad, pero puede revertir genes aportados por el cruzamiento o la mutación. Elegir uniformemente entre los bits elegibles evita favorecer un índice por construcción; **no demuestra que el proceso genético completo esté libre de sesgos**. Las pruebas actuales inspeccionan frecuencias de adición y eliminación en casos simétricos y preservación de élites. Un estudio posterior podría comparar diversidad de población y cuántos genes modificados por los operadores sobreviven a la reparación.

En una prueba preliminar con **16 candidatas y `K=4`**, la búsqueda exhaustiva y la heurística voraz cubrieron **99 de 129 celdas**, mientras que la mejor de 50 selecciones aleatorias cubrió 94. **No son resultados del AG final**. En ese caso pequeño, el AG solo podrá igualar el óptimo exacto; se reportará honestamente si no mejora al método voraz. Para un escenario de 60 candidatas y 8 selecciones existen `C(60,8)=2 558 620 845` combinaciones, de modo que la enumeración exhaustiva deja de ser una referencia práctica para todas las corridas.

## 6. Cuatro corridas experimentales

Se mantuvieron **constantes** datos, celdas, 60 candidatas, `K=8`, radio **20 km**, fitness, selección, cruzamiento, reparación y elitismo. Se cambió **un parámetro por corrida**:

| Corrida | Población | Generaciones | Mutación por gen | Semilla | Propósito |
|---|---:|---:|---:|---:|---|
| 1 | 50 | 100 | 0,02 | 42 | Configuración base. |
| 2 | 100 | 100 | 0,02 | 42 | Explorar efecto de mayor población. |
| 3 | 50 | 100 | 0,05 | 42 | Explorar efecto de mayor mutación. |
| 4 | 50 | 300 | 0,02 | 42 | Explorar efecto de más generaciones. |

Cada corrida conserva cobertura, sitios, cromosoma, curvas, primera evaluación, tiempo y evaluaciones totales en el [archivo final v1](docs/experimentos_finales/v1/informe.md). Se compararon calidad y costo computacional, y se ejecutaron **20 semillas adicionales por configuración** en un análisis separado. Poblaciones mayores y más generaciones consumen más evaluaciones; una mejora observada con una semilla no se atribuye automáticamente al parámetro cambiado. La misma semilla reproduce cada configuración, pero no hace idénticas todas sus decisiones aleatorias. Los cambios de radio, `K` y tamaño de celda se estudiaron por separado.

## 7. Datos, procedencia y controles

La ingestión precargada deberá:

1. Descargar una copia del [registro MINAM](https://www.datosabiertos.gob.pe/dataset/informaci%C3%B3n-del-registro-hist%C3%B3rico-de-ocurrencias-de-incendios-en-la-cobertura-vegetal) o consultar su servicio oficial; conservar **sin cambios** el archivo recibido.
2. Guardar URL y parámetros de consulta, fecha, SHA-256, esquema y licencia/condiciones de uso verificadas.
3. Filtrar Amazonas y el año de referencia; auditar IDs, coordenadas, fechas, nulos, duplicados exactos y posibles reportes espaciales cercanos. El campo `COB_AFECTA` no se interpretará como superficie dañada sin validar sus ceros y unidades.
4. Derivar celdas y sitios candidatos con reglas versionadas y semilla cuando corresponda. Evitar doble conteo mediante unión de identificadores de celda.
5. Congelar un caso de demostración que funcione **sin conexión** una vez descargado.

Los sitios candidatos derivados de registros de incendio **no** son infraestructura existente ni terrenos autorizados. El usuario verá de forma explícita la fuente de cada dato: **observado**, **derivado** o **experimental**.

## 8. Arquitectura y tecnologías

```text
frontend/  React + TypeScript + Vite
   ├─ formulario de escenario y modo manual
   ├─ mapa Leaflet con OpenStreetMap cuando haya conexión
   ├─ gráficos Plotly
   └─ comparación y exportación
          │ HTTP/JSON
backend/   Python + FastAPI + Pydantic
   ├─ core/   modelos de dominio, cobertura, grafo bipartito, AG y referencias
   ├─ api/    esquemas de entrada/salida, carga de escenarios y rutas FastAPI
   ├─ visualization/  diagrama NetworkX para casos pequeños
   └─ tests/  pruebas de contrato, cobertura, optimización y API (estructura conservada)
data/      copia original, caso procesado, auditoría y manifiestos de procedencia
docs/      metodología del grafo, experimentos versionados y guía de demostración; informe final del curso pendiente
```

**Backend actual:** Python 3.12+, FastAPI y Pydantic; la búsqueda exhaustiva limitada usa la biblioteca estándar. **Frontend implementado:** React, TypeScript, Vite, Tailwind CSS, React-Leaflet y Plotly. El cálculo del fitness, las semillas y las restricciones viven en el backend; el frontend presenta entradas y resultados. Las teselas estándar de OpenStreetMap requieren red y muestran atribución; el algoritmo y el caso congelado se ejecutan localmente sin servicios pagos. [Instrucciones del frontend](frontend/README.md) y [decisiones visuales](design/DESIGN.md).

**Contrato API implementado:** `GET /health`, `GET /api/v1/datasets`, `GET /api/v1/datasets/records`, `POST /api/v1/scenarios/preview`, `POST /api/v1/scenarios/graph`, `POST /api/v1/optimize` y `POST /api/v1/experiments/four-runs`. Las respuestas incluyen unidad del fitness, metadatos y estado observado/derivado/experimental de cada capa.

**Complemento didáctico de grafos:** la matriz de cobertura genera un [grafo bipartito NetworkX](docs/grafo_bipartito.md) de sitios candidatos y celdas objetivo. Cada arista corresponde exactamente a un `True` de la matriz; se comprueba con pruebas de consistencia. El diagrama es para escenarios pequeños y no altera cromosoma, fitness ni operadores del AG.

## 9. Plan de construcción

Las fases se hacen **en orden**. Se marca una casilla solo cuando el entregable existe y supera la comprobación indicada. **Las fases 1–6 y la preparación técnica de la demostración están completas; queda la redacción del informe final (fase 7).** La [guía de demostración](docs/guia_demostracion.md), la [auditoría de datos](data/audit_report.md) y la [documentación del backend](backend/README.md) registran el uso y las limitaciones.

### Fase 1 — Datos y caso precargado

- [x] **1.1.** Crear `data/raw/`, `data/processed/` y un script de descarga con URL y parámetros de consulta reproducibles. Guardar la respuesta original de MINAM sin modificarla.
- [x] **1.2.** Registrar fecha de descarga, SHA-256, entidad responsable, cobertura temporal/geográfica, nombres de campos y condiciones de uso en un manifiesto. La ficha del catálogo indica licencia; su aplicación específica al servicio ArcGIS queda por confirmar.
- [x] **1.3.** Auditar filas, IDs, fechas, coordenadas, nulos, duplicados exactos y proximidad espacial. Documentar que los ceros de `COB_AFECTA` son ambiguos y excluir el campo del modelo.
- [x] **1.4.** Filtrar Amazonas 2024 y generar celdas objetivo con un algoritmo documentado. Se reprodujeron las cifras exploratorias: 559 filas y 129 celdas.
- [x] **1.5.** Generar y congelar el conjunto de 60 candidatas hipotéticas. Guardar versión, regla de generación y orden estable de sitios; separar claramente `raw` de datos derivados.

**Fase cerrada cuando:** otra persona puede ejecutar los scripts y obtener los mismos hash, recuentos y celdas usando el archivo congelado. El sistema puede leer el caso sin conexión.

### Fase 2 — Modelos y función de cobertura

- [x] **2.1.** Definir modelos Pydantic para celda objetivo, sitio candidato, escenario y configuración del AG, con unidades explícitas. Ambos modos producen el mismo modelo `Scenario`.
- [x] **2.2.** Validar coordenadas, IDs únicos, conjuntos no vacíos, radio positivo y `1 ≤ K ≤ M`; rechazar entradas incoherentes con mensajes claros.
- [x] **2.3.** Calcular distancias y matriz binaria `aᵢⱼ` con una función determinista. Mantener separado el dato observado del radio experimental y rechazar matrices obsoletas.
- [x] **2.4.** Implementar fitness por **unión de celdas cubiertas**, más porcentaje de cobertura y lista de celdas no cubiertas.
- [x] **2.5.** Probar casos pequeños construidos a mano: dos sitios cubriendo la misma celda, ningún sitio cercano, todos los sitios cercanos y cambios de `K`/radio.

**Fase cerrada:** 19 pruebas de `pytest` verifican contrato, entradas inválidas, solapamiento, cambios de escenario y hash del caso precargado. La cobertura nunca cuenta dos veces una celda y los mismos inputs devuelven el mismo fitness. Comando: `python -m pytest backend/tests -q --basetemp=backend/.pytest_tmp`.

### Fase 3 — Núcleo de optimización y referencias

- [x] **3.1.** Implementar generación aleatoria de cromosomas con exactamente `K` unos y la heurística voraz de **ganancia marginal**.
- [x] **3.2.** Implementar búsqueda exhaustiva para instancias pequeñas y comprobar que su fitness no sea menor que el de aleatorio o voraz.
- [x] **3.3.** Implementar torneo, cruce de un punto, mutación bit-flip por gen, reparación aleatoria de cardinalidad y elitismo de dos individuos.
- [x] **3.4.** Registrar semilla, mejor individuo por generación, evaluaciones y tiempo; conservar una población de tamaño constante y soluciones factibles.
- [x] **3.5.** Probar que cruce/mutación/reparación no cambian élites ni generan cromosomas fuera de `K`, y que una semilla fija reproduce la ejecución. Inspeccionar frecuencias de selección de sitios tras la reparación para detectar sesgos inesperados.

**Fase cerrada:** 25 pruebas de `pytest` (fases 2 y 3) pasan. En un caso manual pequeño el AG devuelve `K` sitios válidos, su historial se reproduce y se contrasta con aleatorio, voraz y óptimo exhaustivo. La prueba corta inicial del caso precargado precedió al [experimento final](docs/experimentos_finales/v1/informe.md). Detalles y ejemplo: [backend/README.md](backend/README.md). `evaluations` mide soluciones completas para AG y aleatorio; en voraz mide ganancias marginales, por lo que esa cifra no es directamente equivalente entre métodos.

### Fase 4 — Backend HTTP

- [x] **4.1.** Configurar FastAPI, dependencias y ejecución local del backend; publicar `GET /health`.
- [x] **4.2.** Publicar el manifiesto del caso precargado con `GET /api/v1/datasets`.
- [x] **4.3.** Implementar `POST /api/v1/scenarios/preview` para validar entradas y devolver celdas, candidatas y matriz de cobertura resumida.
- [x] **4.4.** Implementar `POST /api/v1/optimize` y `POST /api/v1/experiments/four-runs` con parámetros y resultados trazables.
- [x] **4.5.** Probar respuestas correctas y errores de validación con `pytest`/cliente de FastAPI.

**Fase cerrada:** los dos modos consultan el motor por HTTP; las respuestas incluyen unidad del fitness, procedencia, hashes, parámetros y advertencia de interpretación. La suite suma 36 pruebas, incluidas siete de API y cuatro del grafo. El endpoint se probó primero con un caso manual pequeño y después se utilizó para [archivar el caso Amazonas](docs/experimentos_finales/v1/informe.md). Comando de instalación, ejecución y cuerpos de ejemplo: [backend/README.md](backend/README.md).

### Fase 5 — Frontend y visualización

- [x] **5.1.** Configurar React, TypeScript y Vite; conectar el cliente tipado al backend local.
- [x] **5.2.** Construir modo precargado y modo manual para agregar/importar objetivos y candidatas; validar antes de ejecutar.
- [x] **5.3.** Mostrar mapa de datos observados, celdas derivadas, sitios hipotéticos y radios experimentales con leyenda explícita.
- [x] **5.4.** Mostrar solución, celdas cubiertas/no cubiertas, gráfico de convergencia y comparación AG/aleatorio/voraz/exacto pequeño.
- [x] **5.5.** Exportar resultados y configuración en JSON/CSV; comprobar que las etiquetas no afirman detección o protección real.

La interfaz también incluye grafo bipartito, historial local y pantalla de cuatro corridas. La compilación, las pruebas del backend y una prueba funcional de navegador pasan. El rediseño se revisó a 1440 px y 1024 px con [capturas antes/después](design/DESIGN.md). Las pruebas de navegador no reemplazan el [archivo final reproducible de Amazonas](docs/experimentos_finales/v1/informe.md).

**Ampliación didáctica opcional:** permitir selección por ruleta en el panel avanzado una vez que el flujo principal funcione. Si se añade, sus probabilidades deben usar fitness no negativo y tratar explícitamente el caso en que todos los individuos tengan fitness cero (selección uniforme). El valor predeterminado seguirá siendo torneo; las cuatro corridas principales mantendrán torneo fijo. Una comparación torneo/ruleta requerirá un experimento separado con varias semillas.

**Fase cerrada cuando:** un usuario puede crear o cargar un escenario, ejecutar el AG, entender las salidas y repetirlo con la semilla guardada.

### Fase 6 — Experimentos del curso

**Corridas finales archivadas:** [configuración, respuesta API, certificado exacto, 20 semillas, figuras e informe](docs/experimentos_finales/v1/informe.md). El [diagnóstico exploratorio](docs/analisis_experimental/diagnostico_v1.md) justificó cambiar solo el radio del caso original de 35 a 20 km para evitar saturación. Los JSON exploratorios permanecen separados del archivo final.

- [x] **6.1.** Fijar y documentar la versión del caso final (datos, celdas, candidatas, `K`, radio y operadores).
- [x] **6.2.** Ejecutar las **cuatro corridas** de la sección 6; archivar parámetros, semilla, curvas, fitness, evaluaciones y tiempos.
- [x] **6.3.** Comparar cada corrida con aleatorio y voraz; certificar el óptimo con MILP en un análisis separado. Evaluar cobertura frente a **número de evaluaciones y tiempo**, además de cobertura final. No presentar al AG como superior si empata o queda por debajo.
- [x] **6.4.** Sensibilidad de radio y `K`, y [estudio independiente del tamaño de celda](docs/analisis_experimental/cell_size_v1/README.md) con cinco escenarios derivados nuevos y datos originales intactos.
- [x] **6.5.** Ejecutar 20 semillas adicionales por configuración y presentar distribución, separada de las cuatro corridas principales; evitar afirmaciones estadísticas no probadas.

**Fase 6 cerrada:** las cuatro corridas y sus tablas y gráficos son reproducibles. El estudio de tamaño de celda es independiente y no altera el archivo académico v1.

### Fase 7 — Informe y revisión final

- [ ] **7.1.** Redactar las secciones 1–6 del trabajo con problema, variables, cromosoma, fitness, operadores y población inicial.
- [ ] **7.2.** Documentar la implementación Python, los datos, los dos modos de entrada y las cuatro corridas.
- [ ] **7.3.** Redactar conclusiones proporcionales al resultado medido y referencias verificables; separar evidencia de supuestos.
- [x] **7.4.** Comprobar instalación bloqueada con pnpm, compilar, probar API y navegador, verificar enlaces locales y preparar la [demostración](docs/guia_demostracion.md). La revisión bibliográfica externa corresponde al informe final.

**Fase 7 pendiente a petición del equipo:** falta redactar el informe final con las diez secciones del curso. El sistema y la demo funcionan, y las salidas distinguen cobertura geométrica de vigilancia efectiva.

## 10. Estructura del trabajo académico

El informe seguirá: **1)** introducción, definición, objetivos e importancia; **2)** representación cromosómica; **3)** fitness; **4)** cruzamiento y mutación; **5)** selección; **6)** población inicial; **7)** desarrollo en Python; **8)** cuatro corridas; **9)** conclusiones; **10)** referencias. El README sirve como especificación inicial; las decisiones, datos y resultados finales se versionarán en `docs/`.

## 11. Referencias iniciales

- [ONU — Objetivo 13 y meta 13.1](https://sdgs.un.org/goals/goal13).
- [MINAM — registro histórico georreferenciado de incendios](https://www.datosabiertos.gob.pe/dataset/informaci%C3%B3n-del-registro-hist%C3%B3rico-de-ocurrencias-de-incendios-en-la-cobertura-vegetal).
- [CENEPRED — escenario de riesgo ante incendios forestales 2025–2027](https://www.gob.pe/institucion/cenepred/campa%C3%B1as/75059-escenario-de-riesgo-ante-incendios-forestales-plan-multisectorial-2025-2027).
- [SENAMHI — vigilancia de condiciones favorables a incendios](https://idesep.senamhi.gob.pe/portalidesep/idesep_tema_especificos_vigilancia_incendios.jsp).
- [Sakellariou, Sfoungaris y Christopoulou (2022) — optimización y visibilidad de torres](https://doi.org/10.1007/s13753-022-00433-2).
- [Nemhauser, Wolsey y Fisher (1978) — aproximación voraz de funciones submodulares](https://www.cs.cmu.edu/~aarti/Class/10704_Spring15/submod-max.pdf).
