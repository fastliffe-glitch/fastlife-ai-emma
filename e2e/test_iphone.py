"""Parcours réel dans WebKit (moteur de Safari) émulant un iPhone, contre le vrai serveur."""
import os
import re

import pytest
from playwright.sync_api import expect, sync_playwright

URL = os.environ["E2E_URL"]
TOKEN = os.environ["E2E_TOKEN"]


@pytest.fixture(scope="module")
def page():
    with sync_playwright() as p:
        browser = p.webkit.launch()
        context = browser.new_context(**p.devices["iPhone 13"])
        page = context.new_page()
        page.errors = []
        page.on("pageerror", lambda e: page.errors.append(str(e)))
        page.on("console", lambda m: "Content Security Policy" in m.text and page.errors.append(m.text))
        page.on("dialog", lambda d: d.accept())
        yield page
        browser.close()


def tab(page, name):
    page.locator("nav").get_by_role("button", name=name).click()


def no_horizontal_scroll(page):
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")


def shoot(page, path):
    # Playwright injecte une feuille de style pendant la capture, que la CSP refuse.
    # On exige zéro erreur avant, et on n'écarte que les refus de style survenus pendant.
    assert page.errors == []
    page.screenshot(path=path)
    page.wait_for_timeout(300)
    page.errors[:] = [e for e in page.errors if "Refused to apply a stylesheet" not in e]
    assert page.errors == []


def test_journey(page, tmp_path):
    page.goto(URL)
    expect(page.locator("#app")).to_be_hidden()
    page.fill("#token", TOKEN)
    page.get_by_role("button", name="Entrer").click()
    expect(page.locator("#app")).to_be_visible()
    no_horizontal_scroll(page)

    for name, value in dict(equity="10000", risk_pct="1", entry="2000", stop="1995", target="2010",
                            contract_size="100", quote_to_account="1").items():
        page.fill(f"[name={name}]", value)
    page.get_by_role("button", name="Calculer").click()
    expect(page.locator("#risk-out")).to_contain_text("Taille : 0.2 lot")
    shoot(page, "shots/risque.png")

    tab(page, "Structure")
    page.fill("[name=source]", "essai")
    page.fill("[name=csv]", "\n".join(f"2026-01-05T00:{i:02d}:00Z,100,101,99,100" for i in range(12)))
    page.get_by_role("button", name="Analyser").click()
    expect(page.locator("#structure-out")).to_contain_text("NON VÉRIFIÉES")
    expect(page.locator("#structure .warn")).to_be_visible()
    no_horizontal_scroll(page)

    tab(page, "Mémoire")
    page.fill("[name=key]", "test")
    page.fill("[name=value]", "<img src=x onerror=alert(1)>" + "a" * 200)
    page.get_by_role("button", name="Enregistrer").click()
    expect(page.locator("#memory-list li")).to_contain_text("<img src=x")
    assert page.locator("#memory-list img").count() == 0
    no_horizontal_scroll(page)
    shoot(page, "shots/memoire.png")
    page.get_by_role("button", name="Supprimer").click()
    expect(page.locator("#memory-list li")).to_have_count(0)

    tab(page, "Docs")
    doc = tmp_path / "note.txt"
    doc.write_text("contenu du document", encoding="utf-8")
    page.set_input_files("#file", str(doc))
    expect(page.locator("#docs-out")).to_have_text("contenu du document")

    tab(page, "Journal")
    expect(page.locator("#journal-out")).to_contain_text("/risk")
    page.get_by_role("button", name="Se déconnecter").click()
    expect(page.locator("#login")).to_be_visible()
    assert page.errors == []


def test_remember_and_bad_token(page):
    page.goto(URL)
    page.fill("#token", "faux")
    page.get_by_role("button", name="Entrer").click()
    expect(page.locator("#app")).to_be_hidden()
    page.fill("#token", TOKEN)
    page.check("#remember")
    page.get_by_role("button", name="Entrer").click()
    expect(page.locator("#app")).to_be_visible()
    page.reload()
    expect(page.locator("#app")).to_be_visible()
    expect(page).to_have_title(re.compile("FASTLIFE"))
