# Grafo bipartito de cobertura

El grafo es una **representación complementaria** del mismo problema de máxima cobertura. Su conjunto izquierdo contiene sitios candidatos `S`; el derecho contiene celdas objetivo `T`. Hay una arista `(S_j, T_i)` **si y solo si** `a_ij` es `True` en la matriz de cobertura ya calculada. El módulo `backend/core/graph.py` copia esas relaciones y las distancias guardadas; **no vuelve a calcular haversine**.

NetworkX representa ambos conjuntos mediante un `Graph` y el atributo `bipartite` (`0` para sitios, `1` para celdas), siguiendo su [documentación oficial](https://networkx.org/documentation/stable/reference/algorithms/bipartite.html). Las claves internas son tuplas `("site", id)` y `("target", id)` para que un mismo texto de ID en conjuntos diferentes no colisione. `verify_graph_matches_matrix` revisa nodos, radio, posiciones, vecinos y distancias de las aristas.

## Relación con el curso

El notebook de la profesora sobre el viajante usa NetworkX para representar ciudades y conexiones. Aquí también usamos un grafo para describir relaciones, pero **las aristas representan cobertura geométrica**, no trayectos entre ciudades. El cromosoma sigue siendo binario: `x_j=1` selecciona el sitio `j`. La función fitness sigue siendo el número de celdas distintas cubiertas, calculado desde la matriz. No se introducen permutaciones, rutas, PMX ni minimización de longitud.

## Figura didáctica reproducible

Desde la raíz del proyecto:

```powershell
python -m pip install -r backend/requirements-dev.txt
python -m backend.visualization.demo --output docs/figuras/grafo_bipartito_demo.png
```

![Grafo bipartito de un escenario sintético pequeño](figuras/grafo_bipartito_demo.png)

La figura usa **coordenadas sintéticas**: 3 sitios candidatos, 4 celdas objetivo, `K=2` y radio experimental de 7 km. Los cuadrados verdes son sitios seleccionados; los círculos anaranjados son celdas cubiertas; las líneas verdes son aristas incidentes a sitios seleccionados. Las aristas grises muestran relaciones de cobertura de sitios no seleccionados. La posición izquierda/derecha del diagrama es un diseño didáctico, **no una proyección geográfica**.

`plot_coverage_graph` acepta como máximo 40 nodos y 120 aristas por defecto. Para el caso completo de Amazonas, se puede construir y validar el grafo, pero el diagrama se rechaza para evitar una figura ilegible; el frontend debe mostrar el **mapa geográfico**. Las aristas no demuestran línea de visión, capacidad de detección, factibilidad de instalar equipos ni reducción de incendios.
