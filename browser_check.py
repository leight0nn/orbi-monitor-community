"""Optional browser acceptance test. Use only with a temporary app profile."""

import sys

from playwright.sync_api import expect, sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome")
    page = browser.new_page(viewport={"width": 1080, "height": 920})
    page.set_default_timeout(12000)
    page.on("pageerror", lambda e: print(e))
    page.goto(sys.argv[1])
    expect(page.locator("#setup")).to_be_visible()
    page.fill("#orbi", "127.0.0.1")
    page.click("#start")
    expect(page.locator("#invalid")).to_contain_text("private")
    page.fill("#orbi", sys.argv[2])
    page.fill("#bgw", sys.argv[3])
    page.select_option("#interval", "30")
    page.click("#start")
    page.wait_for_selector("#path .card", timeout=40000)
    print(page.locator("#path").inner_text(), page.locator("#advice").inner_text())
    page.click("[data-tab=share]")
    report = page.locator("#report").inner_text(timeout=7000)
    assert (
        report
        and all(x not in report for x in sys.argv[2:])
        and "1.1.1.1" not in report
    )
    page.click("[data-tab=overview]")
    page.click("#theme")
    theme = page.locator("html").get_attribute("data-theme")
    page.uncheck("#autorefresh")
    page.click("#latency summary")
    page.reload()
    expect(page.locator("#path .card").first).to_be_visible()
    assert (
        not page.locator("#autorefresh").is_checked()
        and page.locator("html").get_attribute("data-theme") == theme
    )
    assert not page.locator("#chart").is_visible()
    page.click("#latency summary")
    for width in (1080, 390):
        page.set_viewport_size({"width": width, "height": 920})
        page.click("#theme")
        page.locator("#loss").scroll_into_view_if_needed()
        page.wait_for_timeout(250)
        assert page.evaluate("document.body.scrollWidth<=innerWidth")
        page.screenshot(path=f"data/graph{width}.png")
        for chart in ("chart", "loss"):
            page.locator("#" + chart).hover(position={"x": 85, "y": 90})
            text = page.locator(".tip:visible").inner_text()
            assert ("%" if chart == "loss" else "ms") in text
    print("browser OK")
    browser.close()
