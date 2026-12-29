"""Run with uv run --no-project --with playwright python browser_ranges.py."""

from datetime import datetime, timedelta, timezone
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


ROOT = 'https://orbi.test/'


def dashboard(browser, ages):
    latest = datetime(2026, 1, 3, tzinfo=timezone.utc)
    history = [
        {
            'ts': (latest - timedelta(minutes=age)).isoformat(),
            'diagnosis': {'status': 'ok', 'title': 'Fixture', 'advice': []},
            'hops': {'orbi': {'avg': 3, 'loss_pct': 0}, 'bgw': {}, 'wan': {}},
        }
        for age in ages
    ]
    state = {'config': {'interval': 60}, 'history': history, 'events': []}
    page = browser.new_page()
    page.route('**/*', lambda route: route.abort())
    page.route(ROOT, lambda route: route.fulfill(path=Path(__file__).with_name('community.html')))
    page.route(ROOT + 'state', lambda route: route.fulfill(json=state))
    page.route(ROOT + 'report', lambda route: route.fulfill(body='Fixture'))
    page.goto(ROOT)
    expect(page.locator('#dash')).to_be_visible()
    return page


def check_ranges(browser):
    page = dashboard(browser, [1441, 1440, 361, 360, 61, 60, 0])
    counts = {}
    for label in ('1h', '6h', '24h', 'All'):
        page.get_by_role('button', name=label, exact=True).click()
        counts[label] = int(page.locator('#range').get_attribute('data-count'))
    assert counts == {'1h': 2, '6h': 4, '24h': 6, 'All': 7}, counts
    page.close()


def check_zoom_out(browser):
    page = dashboard(browser, [180, 90, 0])
    page.get_by_role('button', name='1h', exact=True).click()
    count = page.locator('#range')
    expect(count).to_have_attribute('data-count', '1')
    page.get_by_role('button', name='Zoom out').click()
    expect(count).to_have_attribute('data-count', '2')
    page.close()


def check_sparse_zoom_out(browser):
    page = dashboard(browser, [90, 5, 0])
    page.get_by_role('button', name='1h', exact=True).click()
    count = page.locator('#range')
    expect(count).to_have_attribute('data-count', '2')
    page.get_by_role('button', name='Zoom out').click()
    expect(count).to_have_attribute('data-count', '3')
    page.close()


def check_fixed_zoom_out(browser):
    page = dashboard(browser, [120, 70, 50, 25, 0])
    chart = page.locator('canvas').first
    chart.scroll_into_view_if_needed()
    box = chart.bounding_box()
    y = box['y'] + 100
    page.mouse.move(box['x'] + box['width'] * 0.45, y)
    page.mouse.down()
    page.mouse.move(box['x'] + box['width'] * 0.60, y)
    page.mouse.up()
    count = page.locator('#range')
    expect(count).to_have_attribute('data-count', '2')
    zoom_out = page.get_by_role('button', name='Zoom out')
    # The first expansion crosses no probes; the next must keep expanding.
    zoom_out.click()
    expect(count).to_have_attribute('data-count', '2')
    zoom_out.click()
    expect(count).to_have_attribute('data-count', '3')
    zoom_out.click()
    expect(count).to_have_attribute('data-count', '5')
    page.close()


if __name__ == '__main__':
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='chrome')
        check_ranges(browser)
        check_zoom_out(browser)
        check_fixed_zoom_out(browser)
        check_sparse_zoom_out(browser)
        browser.close()
        print('Chart ranges OK')
