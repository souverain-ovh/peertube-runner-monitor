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

    def load(
        payload,
        extra=None,
        empty=False,
        wrong=False,
        invalid=False,
        oversized=False,
        host="test.home.arpa",
        first_id=first,
        second_id=second,
    ):
        page.goto('about:blank')
        page.set_content(
            re.sub(
                r'<script[^>]*></script>|<link[^>]*>|<img[^>]*>',
                '',
                (WEB / 'index.html').read_text(),
            )
        )
        runners = [] if empty else [{'id': first_id, 'instance': payload['instance']}]
        if extra is not None:
            runners.append({'id': second_id, 'instance': extra['instance']})
        responses = {
            'runners.json': {'schema_version': 1, 'runners': runners},
            f'runners/{first_id}/monitor.json': payload,
        }
        if host is not None:
            responses['runners.json']['hostname'] = host
        if extra is not None:
            responses[f'runners/{second_id}/monitor.json'] = payload if wrong else extra
        page.evaluate(
            """({d, oversized})=>{window.__prmTestRequests=[];window.fetch=async(path, options)=>{
            window.__prmTestRequests.push(path);
            if (options.redirect !== 'error' || options.mode !== 'same-origin') throw Error('unsafe fetch');
            if (oversized && path === 'runners.json') return new Response(' '.repeat(1024*1024+1), {headers:{'content-type':'application/json'}});
            return Object.hasOwn(d,path) ? new Response(JSON.stringify(d[path]), {headers:{'content-type':'application/json'}}) : new Response('', {status:404});
        }}""",
            {'d': responses, 'oversized': oversized},
        )
        page.add_style_tag(content=(WEB / 'runner.css').read_text())
        page.add_script_tag(content=(WEB / 'i18n.js').read_text())
        page.add_script_tag(content=(WEB / 'runner.js').read_text())
        if invalid or oversized:
            page.wait_for_function("document.getElementById('notice').dataset.tone==='bad'")
        elif empty:
            page.wait_for_function(
                "document.getElementById('notice').textContent===TRANSLATIONS[document.documentElement.lang].noRunner"
            )
        else:
            page.wait_for_function("!document.getElementById('dashboard').hidden")

    def contrast(foreground, background):
        def luminance(rgb):
            components = [int(x) / 255 for x in re.findall(r'\d+', rgb)[:3]]
            values = [
                x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in components
            ]
            return sum(x * w for x, w in zip(values, (0.2126, 0.7152, 0.0722)))

        a, b = sorted((luminance(foreground), luminance(background)))
        return (b + 0.05) / (a + 0.05)

    def colors(selector, background, prop='color'):
        foreground = page.locator(selector).first.evaluate(f'(e) => getComputedStyle(e).{prop}')
        backdrop = page.locator(background).first.evaluate(
            '(e) => getComputedStyle(e).backgroundColor'
        )
        return contrast(foreground, backdrop)

    load(data)
    assert page.locator('#hostname').text_content() == 'test.home.arpa'
    for fg, bg in [
        ('h1', '.shell'),
        ('.metric .muted', '.metric'),
        ('#service', '.status'),
        ('#export', '#export'),
        ('.result', '.result'),
        ('footer a', '.shell'),
    ]:
        assert colors(fg, bg) >= 4.5, (fg, bg)
    assert colors('#language', '#language', 'borderTopColor') >= 3
    for lang in ['fr', 'en', 'de', 'it', 'es']:
        page.select_option('#language', lang)
        assert page.locator('html').get_attribute('lang') == lang
        assert not page.locator('#notice').is_visible()
        assert page.locator('#rows a').get_attribute('target') == '_blank'
        assert page.get_by_role('group').filter(has=page.get_by_role('img')).count() >= 1
        assert page.locator('#chart').get_by_role('img').count() == 14
        assert all(
            page.locator('#chart .day').nth(i).get_attribute('aria-label') for i in range(14)
        )
        page.set_viewport_size({'width': 320, 'height': 850})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), lang
        region = page.locator('.table-scroll')
        assert region.evaluate('(e) => e.scrollWidth > e.clientWidth')
        region.focus()
        assert region.evaluate('(e) => e === document.activeElement')
        assert region.evaluate('(e) => getComputedStyle(e).outlineStyle') == 'solid'
        page.keyboard.press('ArrowRight')
        page.wait_for_function("document.querySelector('.table-scroll').scrollLeft > 0")
        page.set_viewport_size({'width': 1280, 'height': 900})
    assert page.locator('#instance').get_attribute('target') == '_blank'
    assert not page.locator('a[href*="utm_"]').count()
    page.select_option('#language', 'fr')
    many = copy.deepcopy(data)
    many['jobs'] = [
        dict(data['jobs'][0], id=f'00000000-0000-0000-0000-{i:012x}') for i in range(21)
    ]
    many['totals'].update(
        finished_jobs=21,
        by_type={data['jobs'][0]['type']: 21},
        jobs_with_duration=21,
        jobs_with_video_id=21,
        duration_seconds=63,
    )
    load(many)
    page.locator('#next').focus()
    page.keyboard.press('Enter')
    assert page.locator('#page').text_content() == 'Page 2 sur 2'
    assert page.locator('#prev').evaluate('(e) => e === document.activeElement')
    page.keyboard.press('Enter')
    assert page.locator('#page').text_content() == 'Page 1 sur 2'
    assert page.locator('#next').evaluate('(e) => e === document.activeElement')
    assert page.locator('#notice-live').get_attribute('role') == 'status'
    inactive = copy.deepcopy(data)
    inactive['service'].update(running=False, active_state='inactive', last_connection_event=None)
    load(inactive)
    assert page.locator('#notice').is_visible()
    assert page.locator('#service').get_attribute('data-tone') == 'bad'
    assert page.locator('#notice-live').text_content() == page.locator('#notice').text_content()
    assert colors('#notice', '#notice') >= 4.5
    missing = copy.deepcopy(inactive)
    missing['service'].update(load_state='not-found', sub_state='dead')
    load(missing)
    for lang in ['fr', 'en', 'de', 'it', 'es']:
        page.select_option('#language', lang)
        assert page.locator('#notice').text_content() == page.evaluate(
            'TRANSLATIONS[document.documentElement.lang].alertMissing'
        )
        assert page.locator('#service').text_content() == page.evaluate(
            'TRANSLATIONS[document.documentElement.lang].missing'
        )
        assert page.locator('#total').text_content() == '1'
        assert page.locator('#service').get_attribute('data-tone') == 'bad'
    page.select_option('#language', 'fr')
    legacy = copy.deepcopy(data)
    del legacy['service']['load_state']
    load(legacy)
    assert not page.locator('#notice').is_visible()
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
    assert colors('#notice', '#notice') >= 4.5
    assert not page.locator('#runner-choice').is_visible()
    load(data, other)
    assert page.locator('#runner-choice').is_visible()
    page.select_option('#runner-select', second)
    page.wait_for_function(
        "!document.getElementById('dashboard').hidden && document.getElementById('total').textContent==='0'"
    )
    assert page.locator('#instance').get_attribute('href') == 'https://video.example.net/'
    assert page.locator('#hostname').text_content() == 'test.home.arpa'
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
    custom_id = 'peertube-runner'
    custom = copy.deepcopy(other)
    custom['unit'] = custom_id + '.service'

    load(data, custom, second_id=custom_id)
    page.select_option('#runner-select', custom_id)
    page.wait_for_function(
        "!document.getElementById('dashboard').hidden && "
        "document.getElementById('total').textContent==='0'"
    )
    assert page.locator('#instance').get_attribute('href') == 'https://video.example.net/'
    assert f'runners/{custom_id}/monitor.json' in page.evaluate('window.__prmTestRequests')

    for invalid_id in (
        '../runner',
        '/runner',
        '-runner',
        'runner@instance',
        'runner%20',
        'runner.name',
        'runner\\name',
        'runner\\n',
        'peertube_remote_runner__12345678901',
        'r' * 129,
    ):
        load(data, first_id=invalid_id, invalid=True)
        assert not page.locator('#dashboard').is_visible()
        assert page.evaluate('window.__prmTestRequests') == ['runners.json']

    constructor = copy.deepcopy(data)
    constructor['jobs'][0]['type'] = 'constructor'
    constructor['totals']['by_type'] = {'constructor': 1}
    load(constructor)
    assert page.locator('#rows td').nth(1).text_content() == 'constructor'
    malformed = copy.deepcopy(data)
    malformed['jobs'][0]['video_id'] = '<img src=x onerror=alert(1)>'
    load(malformed, invalid=True)
    assert not page.locator('#dashboard').is_visible()
    load(data, oversized=True)
    assert not page.locator('#dashboard').is_visible()
    load(data, empty=True)
    assert page.locator('#hostname').text_content() == 'test.home.arpa'
    page.select_option('#language', 'en')
    assert page.locator('#hostname').text_content() == 'test.home.arpa'
    page.select_option('#language', 'fr')
    assert not page.locator('#dashboard').is_visible()
    assert not page.locator('#runner-choice').is_visible()
    load(data, host=None)
    assert page.locator('#hostname').text_content() == data['hostname']
    for bad_host in ('<invalid>', 'test.home.arpa\n', '', 42):
        load(data, empty=True, host=bad_host, invalid=True)
        assert not page.locator('#dashboard').is_visible()
    assert not errors, errors
    browser.close()
print(
    'Chromium: 5 langues, liens, bandeau normal/inactif/absent/incident/obsolescence, sélection et isolation des runners, reflow 320px, graphique et clavier OK'
)
