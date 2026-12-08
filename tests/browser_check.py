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
now = int(dt.datetime.now(dt.timezone.utc).timestamp() * 1e6)
data = c.snapshot(example_events(), SERVICE, now, INSTANCE, None)
first = 'peertube_remote_runner'
second = 'peertube_remote_runner__2'
data['unit'] = first + '.service'
other = c.snapshot([], SERVICE, now, 'https://video.example.net', None)
other['unit'] = second + '.service'
with sync_playwright() as pw:
    executable = os.environ.get('CHROMIUM_PATH') or shutil.which('chromium')
    browser = pw.chromium.launch(**({'executable_path': executable} if executable else {}))
    page = browser.new_page(timezone_id='America/New_York')
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))

    def load(payload, extra=None, empty=False, wrong=False):
        page.goto('about:blank')
        page.set_content(
            re.sub(
                r'<script[^>]*></script>|<link[^>]*>|<img[^>]*>',
                '',
                (WEB / 'index.html').read_text(),
            )
        )
        runners = [] if empty else [{'id': first, 'instance': payload['instance']}]
        if extra is not None:
            runners.append({'id': second, 'instance': extra['instance']})
        responses = {
            'runners.json': {'schema_version': 1, 'runners': runners},
            f'runners/{first}/monitor.json': payload,
        }
        if extra is not None:
            responses[f'runners/{second}/monitor.json'] = payload if wrong else extra
        page.evaluate(
            '(d)=>{window.fetch=async(path)=>({ok:Object.hasOwn(d,path),status:404,json:async()=>d[path]})}',
            responses,
        )
        page.add_script_tag(content=(WEB / 'i18n.js').read_text())
        page.add_script_tag(content=(WEB / 'runner.js').read_text())
        if empty:
            page.wait_for_function(
                "document.getElementById('notice').textContent===TRANSLATIONS[document.documentElement.lang].noRunner"
            )
        else:
            page.wait_for_function(
                "!document.getElementById('dashboard').hidden && document.getElementById('total').textContent==='1'"
            )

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
    stale['collected_at'] = c.iso(now - 76 * 60 * 1_000_000)
    load(stale)
    assert page.locator('#notice').is_visible()
    assert page.locator('#service').get_attribute('data-tone') == 'warn'
    assert not page.locator('#runner-choice').is_visible()
    load(data, other)
    assert page.locator('#runner-choice').is_visible()
    page.select_option('#runner-select', second)
    page.wait_for_function(
        "!document.getElementById('dashboard').hidden && document.getElementById('total').textContent==='0'"
    )
    assert page.locator('#instance').get_attribute('href') == 'https://video.example.net/'
    assert page.locator('#rows a').count() == 0
    page.select_option('#runner-select', first)
    page.wait_for_function(
        "!document.getElementById('dashboard').hidden && document.getElementById('total').textContent==='1'"
    )
    assert page.locator('#rows a').get_attribute('href').startswith(INSTANCE + '/')
    load(data, other, wrong=True)
    page.select_option('#runner-select', second)
    page.wait_for_function("document.getElementById('notice').dataset.tone==='bad'")
    assert not page.locator('#dashboard').is_visible()
    assert page.locator('#rows a').count() == 0
    load(data, empty=True)
    assert not page.locator('#dashboard').is_visible()
    assert not page.locator('#runner-choice').is_visible()
    assert not errors, errors
    browser.close()
print(
    'Chromium: 5 langues, liens, bandeau normal/inactif/incident/obsolescence, sélection et isolation des runners OK'
)
