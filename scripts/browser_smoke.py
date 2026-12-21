"""Optional Playwright check. Run from the project root after building the demo."""
import os
from pathlib import Path

from playwright.sync_api import sync_playwright, expect

with sync_playwright() as p:
    args = ["--enable-unsafe-swiftshader"]
    browser = p.chromium.launch(executable_path=os.getenv("CHROMIUM"), args=args)
    page = browser.new_page(reduced_motion="reduce")
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(Path("TacticTwin_Demo.html").resolve().as_uri())
    page.set_default_timeout(18000)
    page.click("#enter")
    page.click("#tune")
    page.click("#suggest")
    expect(page.locator("#results .statLine")).to_have_count(2)
    page.click("#run")
    expect(page.locator("#verdict")).to_contain_text("Intercepted")
    page.click("#reset")
    page.click("#save")
    page.click('nav a[href="#saved"]')
    page.locator("#collection .open").first.click()
    expect(page.locator("#results .statLine")).to_have_count(2)
    page.click('[data-cam="map"]')
    page.click("#pickFrame")
    page.set_input_files("#states", "data/demo/states.jsonl")
    expect(page.locator("#tracking")).to_be_visible()
    page.eval_on_selector("#frameRange", "el=>{el.value=20;el.dispatchEvent(new Event('input'))}")
    expect(page.locator("#playTitle")).to_have_text("Frame 20")
    for width,height in [(320,568),(390,844),(768,1024),(844,390),(1024,768),(1440,900),(1920,1080)]:
        page.set_viewport_size({"width":width,"height":height})
        for route in ["home","studio","analyze","saved"]:
            page.evaluate("route=>location.hash=route",route)
            page.wait_for_selector("#"+route,state="visible")
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"),(width,route)
    assert not errors,errors
    browser.close()
    print("Browser checks passed.")
