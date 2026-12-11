'use strict';
(() => {
  const $ = (id) => document.getElementById(id);
  const ZONE = Intl.DateTimeFormat().resolvedOptions().timeZone;
  const PAGE_SIZE = 20,
    STALE_MS = 4500000,
    HOUR_MS = 3600000,
    RETRY_MS = 300000;
  let refreshTimer;
  let lang = 'fr';
  try {
    const saved = localStorage.getItem('peertube-monitor-language');
    if (Object.hasOwn(TRANSLATIONS, saved)) lang = saved;
  } catch (e) {}
  const own = (obj, key) => (Object.hasOwn(obj, key) ? obj[key] : undefined);
  const tr = (key, vars = {}) =>
    (own(TRANSLATIONS[lang], key) ?? own(TRANSLATIONS.fr, key) ?? key).replace(
      /\{(\w+)\}/g,
      (m, k) => String(own(vars, k) ?? m),
    );
  let fmt, fmtDay, fmtTime, integer, chartDate, chartTick;
  const keyFmt = new Intl.DateTimeFormat('en-CA', {
    timeZone: ZONE,
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  });
  let data = null,
    page = 1,
    busy = false,
    failure = '';
  let runners = [],
    selected = '',
    indexLoaded = false,
    hostname = '';
  const label = (type) => tr(type);
  function applyLanguage() {
    const locale = { fr: 'fr-FR', en: 'en-GB', de: 'de-DE', it: 'it-IT', es: 'es-ES' }[lang];
    fmt = new Intl.DateTimeFormat(locale, {
      timeZone: ZONE,
      dateStyle: 'short',
      timeStyle: 'medium',
    });
    fmtDay = new Intl.DateTimeFormat(locale, {
      timeZone: ZONE,
      day: 'numeric',
      month: 'short',
      year: 'numeric',
    });
    fmtTime = new Intl.DateTimeFormat(locale, { timeZone: ZONE, timeStyle: 'medium' });
    integer = new Intl.NumberFormat(locale);
    chartDate = new Intl.DateTimeFormat(locale, { timeZone: 'UTC', dateStyle: 'long' });
    chartTick = new Intl.DateTimeFormat(locale, {
      timeZone: 'UTC',
      day: 'numeric',
      month: 'numeric',
    });
    document.documentElement.lang = lang;
    $('language').value = lang;
    document.querySelectorAll('[data-i18n]').forEach((n) => {
      n.textContent = tr(n.dataset.i18n);
    });
    document
      .querySelectorAll('[data-i18n-aria]')
      .forEach((n) => n.setAttribute('aria-label', tr(n.dataset.i18nAria)));
    if (data) render();
    else status();
  }
  function originURL(value) {
    try {
      if (
        typeof value !== 'string' ||
        value.length > 2048 ||
        /[\s\\?#%@]/u.test(value) ||
        [...value].some((c) => c.charCodeAt(0) < 32 || c.charCodeAt(0) === 127)
      )
        return null;
      const u = new URL(value);
      return ['https:', 'http:'].includes(u.protocol) &&
        !u.username &&
        !u.password &&
        u.pathname === '/' &&
        !u.search &&
        !u.hash
        ? u
        : null;
    } catch (e) {
      return null;
    }
  }
  const instanceURL = () => originURL(data?.instance);
  const date = (value) =>
    typeof value === 'string' && Number.isFinite(Date.parse(value)) ? new Date(value) : null;
  const format = (value, formatter = fmt) => {
    const d = date(value);
    return d ? formatter.format(d) : '—';
  };
  const number = (value) =>
    Number.isSafeInteger(value) && value >= 0 ? integer.format(value) : '—';
  const duration = (value) => {
    if (typeof value !== 'number' || !Number.isFinite(value) || value < 0) return '—';
    const s = Math.round(value),
      h = Math.floor(s / 3600),
      m = Math.floor((s % 3600) / 60),
      sec = s % 60;
    return [h ? `${h} h` : '', m ? `${m} min` : '', sec || (!h && !m) ? `${sec} s` : '']
      .filter(Boolean)
      .join(' ');
  };
  const dayKey = (d) => {
    const p = Object.fromEntries(keyFmt.formatToParts(d).map((x) => [x.type, x.value]));
    return `${p.year}-${p.month}-${p.day}`;
  };
  const dayOffset = (key, n) => {
    const d = new Date(`${key}T12:00:00Z`);
    d.setUTCDate(d.getUTCDate() + n);
    return d.toISOString().slice(0, 10);
  };
  const el = (tag, cls, text) => {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined) node.textContent = text;
    return node;
  };
  const set = (id, text, tone) => {
    const node = $(id);
    if (node.textContent !== text) node.textContent = text;
    if (id === 'notice') {
      const message = text || tr('dataReady');
      if ($('notice-live').textContent !== message) $('notice-live').textContent = message;
    }
    if (tone) node.dataset.tone = tone;
    else delete node.dataset.tone;
  };
  const uuid = (value) =>
    typeof value === 'string' && /^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/i.test(value);
  const jobType = (value) => typeof value === 'string' && /^[a-z0-9-]{1,80}$/.test(value);
  const count = (value) => Number.isSafeInteger(value) && value >= 0;
  const elapsed = (value) =>
    value === null || (typeof value === 'number' && Number.isFinite(value) && value >= 0);
  const optionalDate = (value) => value === null || !!date(value);
  const shortString = (value) => typeof value === 'string' && value.length <= 255;
  function valid(d) {
    if (
      !d ||
      d.schema_version !== 1 ||
      !originURL(d.instance) ||
      !date(d.collected_at) ||
      !optionalDate(d.history_since) ||
      !shortString(d.hostname) ||
      !d.service ||
      typeof d.service.running !== 'boolean' ||
      !d.totals ||
      !Array.isArray(d.jobs)
    )
      return false;
    const t = d.totals,
      service = d.service;
    if (service.load_state !== undefined && !['loaded', 'not-found'].includes(service.load_state))
      return false;
    if (
      service.load_state === 'not-found' &&
      (service.running || service.active_state !== 'inactive' || service.sub_state !== 'dead')
    )
      return false;
    if (
      !shortString(service.active_state) ||
      !shortString(service.sub_state) ||
      ![null, 'connected', 'connect_error', 'disconnected', 'exit'].includes(
        service.last_connection_event,
      ) ||
      !optionalDate(service.last_connection_event_at) ||
      !optionalDate(service.last_successful_connection_at)
    )
      return false;
    if (
      !count(t.finished_jobs) ||
      t.finished_jobs !== d.jobs.length ||
      d.jobs.length > 100000 ||
      !t.by_type ||
      typeof t.by_type !== 'object' ||
      Array.isArray(t.by_type) ||
      !elapsed(t.duration_seconds)
    )
      return false;
    if (
      ![t.jobs_with_duration, t.jobs_with_video_id, t.distinct_video_ids_observed].every(
        (n) => count(n) && n <= t.finished_jobs,
      )
    )
      return false;
    const ids = new Set(),
      types = new Map(),
      videos = new Set();
    let withDuration = 0,
      withVideo = 0;
    for (const j of d.jobs) {
      if (
        !j ||
        !uuid(j.id) ||
        ids.has(j.id) ||
        !jobType(j.type) ||
        !date(j.finished_at) ||
        !optionalDate(j.started_at) ||
        !elapsed(j.duration_seconds) ||
        !(j.video_id === null || uuid(j.video_id))
      )
        return false;
      ids.add(j.id);
      types.set(j.type, (types.get(j.type) || 0) + 1);
      if (j.duration_seconds !== null) withDuration++;
      if (j.video_id !== null) {
        withVideo++;
        videos.add(j.video_id);
      }
    }
    const entries = Object.entries(t.by_type);
    return (
      entries.length === types.size &&
      entries.length <= 1000 &&
      entries.every(([key, n]) => types.get(key) === n) &&
      withDuration === t.jobs_with_duration &&
      withVideo === t.jobs_with_video_id &&
      videos.size === t.distinct_video_ids_observed
    );
  }
  function status() {
    const notice = $('notice');
    if (!data) {
      notice.hidden = false;
      if (failure)
        set(
          'notice',
          tr('refreshFail', {
            reason:
              failure === 'json' ? tr('badJson') : failure === 'network' ? tr('network') : failure,
          }),
          'bad',
        );
      else
        set(
          'notice',
          tr(indexLoaded ? (runners.length ? 'waitingRunner' : 'noRunner') : 'loading'),
          'warn',
        );
      return;
    }
    const age = Date.now() - Date.parse(data.collected_at),
      stale = age > STALE_MS || age < -60000 || !!failure;
    set('collected', format(data.collected_at));
    set(
      'age',
      age < -60000 ? tr('clock') : tr('ago', { duration: duration(Math.max(0, age / 1000)) }),
    );
    const s = data.service;
    const missing = s.load_state === 'not-found';
    const incident =
      !s.running || ['connect_error', 'disconnected'].includes(s.last_connection_event);
    notice.hidden = !stale && !incident;
    if (failure)
      set(
        'notice',
        `${tr('refreshFail', { reason: failure === 'json' ? tr('badJson') : failure === 'network' ? tr('network') : failure })} · ${tr('kept')}`,
        'warn',
      );
    else if (stale) set('notice', tr('stale'), 'warn');
    else if (incident)
      set(
        'notice',
        tr(missing ? 'alertMissing' : !s.running ? 'alertInactive' : 'alertConnection'),
        'bad',
      );
    else set('notice', '');
    set(
      'service',
      stale
        ? tr('unknownStatus')
        : missing
          ? tr('missing')
          : s.running
            ? tr('active')
            : tr('inactive'),
      stale ? 'warn' : s.running ? 'ok' : 'bad',
    );
    set(
      'service-detail',
      `${stale ? tr('lastStatus') : ''}${s.active_state || tr('unknown')} / ${s.sub_state || tr('unknown')}${missing ? ' / not-found' : ''}`,
    );
    const c = s.last_connection_event;
    if (stale) set('connection', tr('unknownStatus'), 'warn');
    else if (c === 'connect_error' || c === 'disconnected')
      set('connection', tr('incident'), 'bad');
    else if (!s.running) set('connection', tr('unknownStatus'), 'warn');
    else if (c === 'connected') set('connection', tr('observedConnection'), 'ok');
    else set('connection', tr('unconfirmed'), 'warn');
    const eventLabel = {
      connected: tr('connected'),
      connect_error: tr('connect_error'),
      disconnected: tr('disconnected'),
      exit: tr('exit'),
    }[c];
    set(
      'connection-detail',
      eventLabel && s.last_connection_event_at
        ? `${eventLabel} : ${format(s.last_connection_event_at)}`
        : s.last_successful_connection_at
          ? tr('lastSuccess', { date: format(s.last_successful_connection_at) })
          : tr('noConnection'),
    );
  }
  function types() {
    const target = $('types');
    target.replaceChildren();
    const entries = Object.entries(data.totals.by_type)
      .filter(([, v]) => Number.isSafeInteger(v) && v > 0)
      .sort((a, b) => b[1] - a[1]);
    if (!entries.length) {
      target.append(el('p', 'muted small', tr('noJobs')));
      return;
    }
    for (const [type, n] of entries) {
      const item = el('div'),
        row = el('div', 'type-row'),
        track = el('div', 'type-track'),
        fill = el('div', 'type-fill');
      row.append(el('span', '', label(type)), el('strong', '', number(n)));
      fill.style.width = `${Math.min(100, (n / Math.max(1, data.totals.finished_jobs)) * 100)}%`;
      track.append(fill);
      item.append(row, track);
      target.append(item);
    }
  }
  function chart() {
    const target = $('chart');
    target.replaceChildren();
    const today = dayKey(new Date()),
      counts = new Map();
    for (const j of data.jobs) {
      const key = dayKey(date(j.finished_at));
      counts.set(key, (counts.get(key) || 0) + 1);
    }
    const days = Array.from({ length: 14 }, (_, i) => dayOffset(today, i - 13));
    const max = Math.max(1, ...days.map((k) => counts.get(k) || 0));
    for (const k of days) {
      const n = counts.get(k) || 0,
        col = el('div', 'day'),
        track = el('div', 'bar-track'),
        bar = el('div', `bar${n ? '' : ' zero'}`);
      bar.style.height = `${(n / max) * 100}%`;
      const tick = el('span', 'tick', chartTick.format(new Date(k + 'T12:00:00Z')));
      col.title = tr('chartTip', {
        date: chartDate.format(new Date(k + 'T12:00:00Z')),
        n: number(n),
      });
      col.setAttribute('role', 'img');
      col.setAttribute('aria-label', col.title);
      track.append(bar);
      col.append(el('span', 'qty', n ? number(n) : '0'), track, tick);
      target.append(col);
    }
  }
  function filtered() {
    if (!data) return [];
    const p = $('period').value,
      t = $('type').value,
      earliest = p === 'all' ? null : dayOffset(dayKey(new Date()), 1 - Number(p));
    return data.jobs
      .filter(
        (j) =>
          (t === 'all' || j.type === t) && (!earliest || dayKey(date(j.finished_at)) >= earliest),
      )
      .sort((a, b) => Date.parse(b.finished_at) - Date.parse(a.finished_at));
  }
  function history() {
    if (!data) return;
    const jobs = filtered(),
      pages = Math.max(1, Math.ceil(jobs.length / PAGE_SIZE));
    page = Math.min(pages, Math.max(1, page));
    const target = $('rows');
    target.replaceChildren();
    for (const j of jobs.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE)) {
      const row = el('tr');
      row.append(
        el('td', '', format(j.finished_at)),
        el('td', '', label(j.type)),
        el('td', '', duration(j.duration_seconds)),
      );
      const video = el('td', 'video-id');
      const id = typeof j.video_id === 'string' ? j.video_id : '';
      const base = instanceURL();
      if (id) {
        video.title = id;
        if (base && /^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/i.test(id)) {
          const a = el('a', '', id);
          a.href = new URL('/videos/watch/' + id, base).href;
          a.target = '_blank';
          a.rel = 'noopener noreferrer';
          a.title = id + ' — ' + tr('openVideo');
          video.append(a);
        } else video.textContent = id;
      } else video.textContent = '—';
      const result = el('td');
      result.append(el('span', 'result', tr('completed')));
      row.append(video, result);
      target.append(row);
    }
    if (!jobs.length) {
      const row = el('tr'),
        td = el('td', 'muted', tr('noSelection'));
      td.colSpan = 5;
      row.append(td);
      target.append(row);
    }
    set('count', tr('count', { n: number(jobs.length), total: number(data.totals.finished_jobs) }));
    set('page', tr('pageOf', { page: number(page), pages: number(pages) }));
    $('prev').disabled = page === 1;
    $('next').disabled = page === pages;
    $('export').disabled = !jobs.length;
  }
  function render() {
    const t = data.totals;
    const base = instanceURL();
    const instance = $('instance');
    instance.textContent = base ? base.host : '—';
    if (base) instance.href = base.href;
    else instance.removeAttribute('href');
    set('hostname', hostname || data.hostname || '—');
    set(
      'history-since',
      date(data.history_since)
        ? tr('since', { date: format(data.history_since, fmtDay) })
        : tr('observed'),
    );
    status();
    set('total', number(t.finished_jobs));
    set('videos', number(t.distinct_video_ids_observed));
    set(
      'video-coverage',
      tr('videoCoverage', { n: number(t.jobs_with_video_id), total: number(t.finished_jobs) }),
    );
    set('duration', duration(t.duration_seconds));
    set(
      'duration-coverage',
      tr('durationCoverage', { n: number(t.jobs_with_duration), total: number(t.finished_jobs) }),
    );
    const last = data.jobs.reduce(
      (a, b) => (!a || Date.parse(b.finished_at) > Date.parse(a.finished_at) ? b : a),
      null,
    );
    set('last-job', last ? format(last.finished_at, fmtDay) : '—');
    set('last-job-time', last ? format(last.finished_at, fmtTime) : tr('noObserved'));
    const type = $('type'),
      previous = type.value;
    type.replaceChildren(new Option(tr('allTypes'), 'all'));
    for (const name of [...new Set(data.jobs.map((j) => j.type))].sort())
      type.add(new Option(label(name), name));
    if ([...type.options].some((o) => o.value === previous)) type.value = previous;
    types();
    chart();
    history();
  }
  function validateIndex(index) {
    if (
      !index ||
      index.schema_version !== 1 ||
      !Array.isArray(index.runners) ||
      index.runners.length > 1000
    )
      throw new Error('json');
    if (
      Object.hasOwn(index, 'hostname') &&
      (typeof index.hostname !== 'string' ||
        !shortString(index.hostname) ||
        !index.hostname.length ||
        /[^A-Za-z0-9._-]/.test(index.hostname))
    )
      throw new Error('json');
    const seen = new Set();
    for (const runner of index.runners) {
      if (
        !runner ||
        typeof runner.id !== 'string' ||
        !/^[A-Za-z0-9][A-Za-z0-9_-]{0,127}$/.test(runner.id) ||
        (runner.id.startsWith('peertube_remote_runner__') &&
          !/^peertube_remote_runner__[0-9]{1,10}$/.test(runner.id)) ||
        seen.has(runner.id) ||
        typeof runner.instance !== 'string'
      )
        throw new Error('json');
      if (!originURL(runner.instance)) throw new Error('json');
      seen.add(runner.id);
    }
    return index;
  }
  function clearDashboard() {
    data = null;
    page = 1;
    $('dashboard').hidden = true;
    $('instance').removeAttribute('href');
    $('instance').textContent = '—';
    set('hostname', hostname || '—');
    $('period').value = 'all';
    $('type').replaceChildren(new Option(tr('allTypes'), 'all'));
    for (const id of ['rows', 'chart', 'types']) $(id).replaceChildren();
    $('export').disabled = true;
  }
  function updateIndex(index) {
    const old = runners.find((r) => r.id === selected);
    runners = index.runners;
    hostname = index.hostname || '';
    set('hostname', hostname || data?.hostname || '—');
    indexLoaded = true;
    if (!runners.some((r) => r.id === selected)) selected = runners[0]?.id || '';
    const current = runners.find((r) => r.id === selected);
    if (!old || !current || old.id !== current.id || old.instance !== current.instance)
      clearDashboard();
    const select = $('runner-select');
    select.replaceChildren(...runners.map((r) => new Option(`${r.id} — ${r.instance}`, r.id)));
    select.value = selected;
    $('runner-choice').hidden = runners.length < 2;
    return current;
  }
  async function fetchJSON(path) {
    const limit = path === 'runners.json' ? 1024 * 1024 : 64 * 1024 * 1024;
    const response = await fetch(path, {
      cache: 'no-store',
      credentials: 'same-origin',
      mode: 'same-origin',
      redirect: 'error',
      signal: AbortSignal.timeout(15000),
    });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    if (
      !/^application\/json(?:\s*;|$)/i.test(response.headers.get('content-type') || '') ||
      !response.body ||
      Number(response.headers.get('content-length')) > limit
    )
      throw new Error('json');
    const reader = response.body.getReader(),
      decoder = new TextDecoder('utf-8', { fatal: true });
    let size = 0;
    const chunks = [];
    try {
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        size += value.byteLength;
        if (size > limit) throw new Error('json');
        chunks.push(decoder.decode(value, { stream: true }));
      }
      chunks.push(decoder.decode());
      return JSON.parse(chunks.join(''));
    } catch {
      await reader.cancel().catch(() => {});
      throw new Error('json');
    } finally {
      reader.releaseLock();
    }
  }
  async function refresh() {
    if (busy) return;
    busy = true;
    const runnerHadFocus = document.activeElement === $('runner-select');
    $('runner-select').disabled = true;
    try {
      const current = updateIndex(validateIndex(await fetchJSON('runners.json')));
      failure = '';
      if (!current) {
        status();
        return;
      }
      const next = await fetchJSON(`runners/${current.id}/monitor.json`);
      if (
        !valid(next) ||
        next.unit !== current.id + '.service' ||
        next.instance !== current.instance
      )
        throw new Error('json');
      data = next;
      render();
      $('dashboard').hidden = false;
    } catch (e) {
      failure = e.message === 'json' || /^HTTP [0-9]+$/.test(e.message) ? e.message : 'network';
      status();
    } finally {
      busy = false;
      $('runner-select').disabled = false;
      if (runnerHadFocus && document.activeElement === document.body && !$('runner-choice').hidden)
        $('runner-select').focus();
      scheduleRefresh();
    }
  }
  function scheduleRefresh() {
    clearTimeout(refreshTimer);
    const next = data ? Date.parse(data.collected_at) + HOUR_MS + 90000 : 0;
    const delay =
      indexLoaded && !runners.length && !failure
        ? HOUR_MS
        : failure || next <= Date.now()
          ? RETRY_MS
          : Math.min(HOUR_MS, Math.max(1000, next - Date.now()));
    refreshTimer = setTimeout(refresh, delay);
  }
  function csv() {
    const quote = (v) => {
      let s = String(v ?? '');
      if (/^(?:[\t\r\n]|\s*[=+\-@])/.test(s)) s = "'" + s;
      return '"' + s.replaceAll('"', '""') + '"';
    };
    const lines = [
      [tr('csvJob'), tr('type'), tr('csvStart'), tr('csvEnd'), tr('csvDuration'), tr('csvVideo')],
      ...filtered().map((j) => [
        j.id,
        j.type,
        j.started_at,
        j.finished_at,
        j.duration_seconds,
        j.video_id,
      ]),
    ];
    const blob = new Blob(
      ['\ufeff' + lines.map((r) => r.map(quote).join(';')).join('\r\n') + '\r\n'],
      { type: 'text/csv;charset=utf-8' },
    );
    const url = URL.createObjectURL(blob),
      a = el('a');
    a.href = url;
    a.download = `peertube-contributions-${selected}-${dayKey(new Date())}.csv`;
    document.body.append(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  $('language').addEventListener('change', () => {
    lang = $('language').value;
    try {
      localStorage.setItem('peertube-monitor-language', lang);
    } catch (e) {}
    applyLanguage();
  });
  applyLanguage();
  $('runner-select').addEventListener('change', () => {
    selected = $('runner-select').value;
    clearDashboard();
    failure = '';
    status();
    refresh();
  });
  $('period').addEventListener('change', () => {
    page = 1;
    history();
  });
  $('type').addEventListener('change', () => {
    page = 1;
    history();
  });
  $('prev').addEventListener('click', () => {
    page--;
    history();
    if ($('prev').disabled) $('next').focus();
  });
  $('next').addEventListener('click', () => {
    page++;
    history();
    if ($('next').disabled) $('prev').focus();
  });
  $('export').addEventListener('click', csv);
  refresh();
  setInterval(status, 10000);
  document.addEventListener('visibilitychange', () => {
    if (!document.hidden) {
      status();
      if (data && Date.now() - Date.parse(data.collected_at) > HOUR_MS + 90000) refresh();
    }
  });
})();
