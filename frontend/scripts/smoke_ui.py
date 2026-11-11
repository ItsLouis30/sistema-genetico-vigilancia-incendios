"""Prueba funcional local con un escenario manual pequeño, sin alterar datos MINAM."""

import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT / ".visual-qa-tools"))
from playwright.sync_api import sync_playwright  # noqa: E402


with sync_playwright() as playwright:
    browser = playwright.chromium.launch(
        executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe", headless=True
    )
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto("http://127.0.0.1:5173/", wait_until="domcontentloaded")
    page.get_by_text("559 registros observados").wait_for(timeout=20000)
    page.get_by_role("button", name="Abrir controles de capas").click()
    assert page.get_by_label("Registros MINAM").is_checked()
    page.get_by_label("Todos los candidatos").check()
    page.get_by_label("Todos los candidatos").uncheck()

    page.get_by_role("button", name="Editar origen, sectores y candidatos").click()
    page.get_by_role("dialog", name="Configurar escenario").wait_for()
    page.get_by_role("heading", name="Configuración de escenario").wait_for()
    page.get_by_role("button", name="Entrada manual").click()
    targets_section = page.get_by_role("heading", name="Sectores objetivo").locator("xpath=../..")
    targets_section.get_by_role("button", name="CSV").click()
    page.locator('input[type="file"]').set_input_files({
        "name": "targets.csv", "mimeType": "text/csv",
        "buffer": b"id,latitude,longitude\nT1,-6.0,-78.0\nT2,-6.5,-78.2\n",
    })
    page.get_by_label("targets 2 ID").wait_for()
    sites_section = page.get_by_role("heading", name="Sitios candidatos").locator("xpath=../..")
    for i, (identifier, lat, lon) in enumerate((("S1", "-6.01", "-78.01"), ("S2", "-6.51", "-78.21")), 1):
        sites_section.get_by_role("button", name="Agregar").click()
        page.get_by_label(f"candidate_sites {i} ID").fill(identifier)
        page.get_by_label(f"candidate_sites {i} latitud").fill(lat)
        page.get_by_label(f"candidate_sites {i} longitud").fill(lon)
    page.get_by_label("Sitios a seleccionar (K)").fill("1")
    page.get_by_label("Radio experimental (km)").fill("35")
    page.get_by_role("button", name="Validar y aplicar escenario").click()
    page.get_by_role("dialog", name="Configurar escenario").wait_for(state="hidden", timeout=20000)
    page.get_by_text("Celdas objetivo").first.wait_for()
    assert page.locator(".map-frame .leaflet-marker-icon, .map-frame .leaflet-interactive").count() >= 2

    page.get_by_role("button", name="Ejecutar y actualizar mapa").click()
    page.get_by_role("heading", name="Última ejecución").wait_for()
    assert page.get_by_role("button", name="Volver a ejecutar y actualizar mapa").is_visible()
    assert page.get_by_text("Cobertura geométrica", exact=False).first.is_visible()
    page.get_by_role("button", name="Parámetros de esta corrida").click()
    page.get_by_label("Ubicaciones a elegir (K)").fill("2")
    page.get_by_text("Hay cambios sin ejecutar").wait_for()
    page.get_by_role("button", name="Volver a ejecutar y actualizar mapa").click()
    page.get_by_text("100.0%", exact=True).wait_for(timeout=30000)
    assert page.get_by_text("Hay cambios sin ejecutar").count() == 0
    result_capture = PROJECT / "design" / "review" / "after-result-manual.png"
    page.screenshot(path=str(result_capture), full_page=True)
    page.get_by_role("button", name="Comparación").click()
    page.get_by_role("heading", name="Resultados calculados").wait_for()
    page.get_by_role("button", name="Grafo bipartito").click()
    page.locator(".graph-svg").wait_for(timeout=20000)
    page.get_by_role("button", name="Cuatro corridas").click()
    page.get_by_role("button", name="Ejecutar cuatro corridas").click()
    page.get_by_role("heading", name="Qué muestran estos resultados").wait_for(timeout=30000)
    page.get_by_role("button", name="Historial").click()
    assert page.locator(".data-table tbody tr").count() == 3
    assert not errors, errors
    fallback = browser.new_page(viewport={"width": 1024, "height": 768})
    fallback.route("**/tile.openstreetmap.org/**", lambda route: route.abort())
    fallback.goto("http://127.0.0.1:5173/", wait_until="domcontentloaded")
    fallback.get_by_text("Mapa base no disponible", exact=False).wait_for(timeout=20000)
    assert fallback.get_by_role("button", name="Reintentar").is_visible()
    fallback.close()
    print("Smoke UI: panel integrado, capas, CSV, escenario manual, AG, comparación, grafo, cuatro corridas e historial OK")
    browser.close()
