"""Contrasta pantalla experimental con la respuesta real de FastAPI; captura QA, no informe final."""

import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT / ".visual-qa-tools"))
from playwright.sync_api import sync_playwright  # noqa: E402

output = Path(sys.argv[1])
with sync_playwright() as playwright:
    browser = playwright.chromium.launch(
        executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe", headless=True
    )
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto("http://127.0.0.1:5173/", wait_until="domcontentloaded")
    page.get_by_text("559 registros observados").wait_for(timeout=20000)
    page.get_by_label("Radio geométrico (km)").fill("20")
    page.get_by_role("button", name="Ejecutar y actualizar mapa").click()
    page.get_by_role("heading", name="Última ejecución").wait_for(timeout=30000)
    page.get_by_role("button", name="Cuatro corridas").click()
    with page.expect_response(lambda response: "/api/v1/experiments/four-runs" in response.url) as pending:
        page.get_by_role("button", name="Ejecutar cuatro corridas").click()
    response = pending.value
    assert response.status == 200, response.status
    body = response.json()
    fitness = [run["result"]["coverage"]["fitness"] for run in body["runs"]]
    assert fitness == [96, 97, 94, 96], fitness
    page.get_by_role("heading", name="Qué muestran estos resultados").wait_for(timeout=30000)
    assert "97" in page.locator(".experiment-highlights strong").first.inner_text()
    rows = page.locator(".experiment-table tbody tr")
    assert rows.count() == 4
    for index, run in enumerate(body["runs"]):
        details = rows.nth(index).inner_text()
        value = run["result"]
        first = next(record for record in value["history"]
                     if record["best_fitness"] == value["coverage"]["fitness"])
        assert f"{value['coverage']['fitness']}/129" in details
        assert f"Gen. {first['generation']}" in details
        assert len(value["coverage"]["selected_site_ids"]) == 8
        assert page.locator(".experiment-site-grid > div").nth(index).locator("span").count() == 8
    assert "Empate" in rows.nth(0).inner_text() and "Empate" in rows.nth(3).inner_text()
    page.get_by_role("button", name="Por evaluaciones").click()
    assert page.get_by_role("button", name="Por evaluaciones").get_attribute("aria-pressed") == "true"
    page.get_by_label("Promedio").check()
    plot = page.locator(".experiment-chart .js-plotly-plot").evaluate(
        "el => ({count: el.data.length, x: el.data[0].x, y: el.data[0].y})"
    )
    history = body["runs"][0]["result"]["history"]
    assert plot["count"] == 8
    assert plot["x"] == [record["evaluations"] for record in history]
    assert plot["y"] == [record["best_fitness"] for record in history]
    page.screenshot(path=str(output), full_page=True)
    assert not errors, errors
    print(f"QA cuatro corridas: FastAPI={fitness}; tabla, primera generación, sitios, eje evaluaciones y promedio OK; captura={output}")
    browser.close()
