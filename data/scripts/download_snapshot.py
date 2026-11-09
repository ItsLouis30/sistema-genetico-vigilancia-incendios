"""Descarga una instantánea inmutable de incendios MINAM en Amazonas 2024.

Uso: python -X utf8 data/scripts/download_snapshot.py [--snapshot-id NOMBRE]
No sobrescribe archivos existentes. Requiere requests e Internet solo al descargar.
"""

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
LAYER_URL = (
    "https://geoservidorperu.minam.gob.pe/arcgis/rest/services/"
    "Servicios_GeoPERU/ServicioRHI_MINAM/MapServer/0"
)
QUERY_URL = LAYER_URL + "/query"
CATALOG_URL = (
    "https://www.datosabiertos.gob.pe/dataset/informaci%C3%B3n-del-registro-"
    "hist%C3%B3rico-de-ocurrencias-de-incendios-en-la-cobertura-vegetal"
)
WHERE = "NOMBDEP = 'AMAZONAS' AND FEC_EMERGE LIKE '%2024'"
PAGE_SIZE = 1000


def fetch(session: requests.Session, url: str, params: dict) -> bytes:
    response = session.get(url, params=params, timeout=60)
    response.raise_for_status()
    payload = response.json()
    if "error" in payload:
        raise RuntimeError(f"ArcGIS: {payload['error']}")
    return response.content


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot-id", default="minam_amazonas_2024_v1")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{2,80}", args.snapshot_id):
        parser.error("--snapshot-id debe contener solo minúsculas, números, _ o -")
    target = ROOT / "data" / "raw" / args.snapshot_id
    if target.exists():
        raise SystemExit(f"La instantánea ya existe y no se sobrescribirá: {target}")

    with requests.Session() as session:
        layer_bytes = fetch(session, LAYER_URL, {"f": "json"})
        count_params = {"where": WHERE, "returnCountOnly": "true", "f": "json"}
        count_bytes = fetch(session, QUERY_URL, count_params)
        count = int(json.loads(count_bytes)["count"])
        query_params = {
            "where": WHERE,
            "outFields": "*",
            "returnGeometry": "true",
            "outSR": "4326",
            "orderByFields": "OBJECTID ASC",
            "f": "json",
        }
        pages: list[tuple[str, bytes]] = []
        observed = 0
        for offset in range(0, count, PAGE_SIZE):
            params = {**query_params, "resultOffset": offset, "resultRecordCount": PAGE_SIZE}
            page_bytes = fetch(session, QUERY_URL, params)
            features = json.loads(page_bytes)["features"]
            observed += len(features)
            pages.append((f"page_{offset:04d}.json", page_bytes))
        if observed != count:
            raise RuntimeError(f"La consulta cambió durante la descarga: count={count}, filas={observed}")

    # La escritura empieza solo después de descargar y validar todas las respuestas.
    target.mkdir(parents=True, exist_ok=False)
    files = [("layer_metadata.json", layer_bytes), ("count_response.json", count_bytes), *pages]
    file_info = []
    for name, content in files:
        (target / name).write_bytes(content)  # bytes exactos de la respuesta HTTP
        file_info.append({"name": name, "bytes": len(content), "sha256": hashlib.sha256(content).hexdigest()})
    layer = json.loads(layer_bytes)
    manifest = {
        "snapshot_id": args.snapshot_id,
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "publisher": "Ministerio del Ambiente (MINAM), Perú",
        "catalog_url": CATALOG_URL,
        "catalog_license_label": "Open Data Commons Attribution License (según ficha del catálogo; alcance del servicio ArcGIS por confirmar)",
        "layer_url": LAYER_URL,
        "query_url": QUERY_URL,
        "where": WHERE,
        "count_request_params": count_params,
        "page_request_base_params": query_params,
        "page_size": PAGE_SIZE,
        "reported_count": count,
        "downloaded_count": observed,
        "response_geometry_out_srid": 4326,
        "layer_extent_spatial_reference": layer.get("extent", {}).get("spatialReference"),
        "field_schema": [{"name": field["name"], "type": field["type"], "alias": field.get("alias")}
                         for field in layer.get("fields", [])],
        "files": file_info,
        "notes": [
            "Los registros históricos no equivalen necesariamente a incendios independientes.",
            "La capa puede cambiar; esta instantánea se usa sin acceso a red.",
            "No se infieren unidades de COB_AFECTA ni validez de sus ceros.",
        ],
    }
    (target / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({"snapshot": str(target), "count": observed, "files": file_info},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
