"""Tests Chromium : nécessite Playwright et Chromium, seulement pour développer."""
import copy
import datetime as dt
import os
import shutil
from pathlib import Path
import re
import sys

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import collector as c
from test_collector import example_events, SERVICE, INSTANCE

WEB = Path(__file__).resolve().parents[1] / 'web'
now = int(dt.datetime.now(dt.timezone.utc).timestamp()*1e6)
data = c.snapshot(example_events(), SERVICE, now, INSTANCE, None)
with sync_playwright() as pw:
    executable = os.environ.get('CHROMIUM_PATH') or shutil.which('chromium')
    browser = pw.chromium.launch(**({'executable_path': executable} if executable else {}))
    page = browser.new_page(timezone_id='America/New_York')
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))

    def load(payload):
        page.goto('about:blank')
        page.set_content(re.sub(r'<script[^>]*></script>|<link[^>]*>|<img[^>]*>', '', (WEB/'index.html').read_text()))
        page.evaluate('(d)=>{window.fetch=async()=>({ok:true,json:async()=>d})}', payload)
        page.add_script_tag(content=(WEB/'i18n.js').read_text())
        page.add_script_tag(content=(WEB/'runner.js').read_text())
        page.wait_for_function("document.getElementById('total').textContent==='1'")

    load(data)
    for lang in ['fr', 'en', 'de', 'it', 'es']:
        page.select_option('#language', lang)
        assert page.locator('html').get_attribute('lang') == lang
        assert not page.locator('#notice').is_visible()
        assert page.locator('#rows a').get_attribute('target') == '_blank'
    assert page.locator('#instance').get_attribute('target') == '_blank'
    assert not page.locator('a[href*="utm_"]').count()
    inactive = copy.deepcopy(data)
    inactive['service'].update(running=False, active_state='inactive', last_connection_event=None)
    load(inactive)
    assert page.locator('#notice').is_visible()
    assert page.locator('#service').get_attribute('data-tone') == 'bad'
    incident = copy.deepcopy(data)
    incident['service']['last_connection_event'] = 'connect_error'
    load(incident)
    assert page.locator('#notice').is_visible()
    assert page.locator('#connection').get_attribute('data-tone') == 'bad'
    stale = copy.deepcopy(data)
    stale['collected_at'] = c.iso(now-76*60*1_000_000)
    load(stale)
    assert page.locator('#notice').is_visible()
    assert page.locator('#service').get_attribute('data-tone') == 'warn'
    assert not errors, errors
    browser.close()
print('Chromium: 5 langues, liens, bandeau normal/inactif/incident/obsolescence OK')
