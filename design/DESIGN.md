# Vigía Forestal — sistema visual

## Dirección

Workspace geoespacial de análisis para una exposición universitaria. El mapa ocupa aproximadamente el 70–75 % del ancho disponible a 1440 px y alrededor del 70 % en tablet de 1024 px. El foco visual corresponde a la relación entre registros, celdas y ubicaciones, no a una colección de tarjetas administrativas.

La paleta **Forest Dark** conserva los tokens en `frontend/src/index.css`: fondo `#111816`, panel `#1C2723`, superficie elevada `#293730`, salvia `#85B89A`, ámbar `#E7A766`, azul grisáceo `#90A8B4`, texto `#F0F4F0` y divisores `#34453D`. La salvia destaca la acción principal y la selección; el ámbar identifica registros históricos. La fuente es Manrope Variable.

## Composición

- Navegación compacta de iconos con nombre accesible y foco visible.
- Barra superior breve con escenario, fuente y conexión.
- Mapa continuo sin tarjeta exterior; título y controles discretos dentro del área cartográfica.
- Panel lateral único para cobertura, parámetros y última ejecución. Los valores permanecen vacíos hasta una respuesta real del backend.
- Banda inferior para convergencia y sitios seleccionados. Las otras seis vistas conservan sus funciones y usan superficies de menor contraste y menos bordes.
- A menos de 800 px, el panel lateral pasa bajo el mapa; a 700 px la navegación se ubica abajo.

## Mapa y procedencia

La capa previa de CARTO Dark Matter mostraba `API KEY REQUIRED` porque [CARTO exige ahora una clave para usar ese mapa base](https://carto.com/blog/positron-dark-matter-new-look/). Se reemplazó por `https://tile.openstreetmap.org/{z}/{x}/{y}.png` con atribución visible a OpenStreetMap. Su [política de uso](https://operations.osmfoundation.org/policies/tiles/) permite la visualización interactiva normal; la aplicación no precarga áreas o niveles de zoom. Un filtro CSS oscurece solamente la imagen de las teselas, no los datos ni la atribución.

Los registros observados y las celdas derivadas se agrupan en pantalla al alejarse. Un clic acerca el mapa; al ampliar se muestran individualmente. Este agrupamiento es **solo visual**: la matriz y el fitness siguen calculándose en FastAPI con cada celda original. Los candidatos no seleccionados están ocultos por defecto en el caso precargado y disponibles desde «Capas»; durante la entrada manual aparecen para facilitar la revisión. Si la capa base falla, se muestra un mensaje con «Reintentar» y las geometrías siguen sobre el plano oscuro.

## Evidencia de revisión

- [Antes, 1440 × 900](review/before-1440.png): sidebar ancha, tarjetas repetidas y marca de clave requerida en el mapa.
- [Después, 1440 × 900](review/after-1440.png): mapa continuo, panel de análisis y teselas sin marca.
- [Después, tablet 1024 × 768](review/after-tablet-1024.png): mapa y panel legibles con navegación compacta.
- [Resultado de prueba manual](review/after-result-manual.png): composición tras una optimización real sobre dos sectores y dos sitios ingresados en la prueba funcional. No representa el experimento final de Amazonas.

Chrome headless cargó teselas OpenStreetMap con respuestas HTTP 200, sin errores de página ni mensaje de clave requerida. La prueba de interfaz recorrió siete vistas, capas, CSV manual, validación, AG, comparación, grafo, cuatro corridas de un caso manual de prueba e historial. Las corridas académicas finales del escenario Amazonas siguen pendientes.
