// Fork-only feedback. No API calls, account lookups, raw error text or automatic uploads.
'use strict';
(() => {
  const owner = 'zemabinks', name = 'save-garage', fork = owner + '/' + name;
  const repo = 'https://github.com/' + fork, issues = repo + '/issues';
  const form = file => issues + '/new?template=' + file + '.yml';
  const urls = Object.freeze({repo, issues, chooser: issues + '/new/choose', releases: repo + '/releases',
    bug: form('bug_report'), feature: form('feature_request'), update: form('update_request'), support: form('technical_support')});
  const pages = new Map([['connect','PS5 pairing'], ['download','Save importing'], ['send','Save exporting'],
    ['edit','Save editor'], ['library','Save library'], ['editor-preview','Editor preview']]);
  const stages = new Set(['console_connected','waiting_console','connecting','pairing','downloading','uploading',
    'pair_waiting_console','pair_reading','reading_list','choose_account','waiting_receipts','key_gate',
    'enc_checking','enc_preparing','recover_check','need_power','importing','pair_key_retry','line_wait','decrypting','encrypting','preparing','transferring','finishing']);
  const milestones = new Set(['save_selected','originals_kept','backup_checked','manifest_ready',
    'data_connected','some_receipts','all_receipts']);
  const summaries = new Map([
    ['pair_failed','PS5 pairing did not finish.'], ['console_not_found','Console discovery failed.'],
    ['key_timeout','The key service timed out.'], ['upload_failed','Sending the save failed.'],
    ['download_failed','Downloading the save failed.'], ['disk_full','Insufficient disk space.'],
    ['garlic_unreachable','The key service was unreachable.']
  ]);

  // Only accept exact keys from the editor's static problem catalogue. Never use titles,
  // messages, console values, logs, route parameters or text copied from the page.
  function prepare({version, platform, view, garage, code, stage, confirmed}, problems) {
    if (window.SGPrivacy?.on('diagnostics')) {
      platform = ''; code = ''; stage = ''; confirmed = ''; view = ''; garage = false;
    }
    const build = typeof version === 'string' && /^\d{1,3}\.\d{1,3}\.\d{1,3}(-dev\.\d{1,4})?$/.test(version) ? version : '';
    const system = /^Mac/i.test(platform) ? 'macOS' : /^Win/.test(platform) ? 'Windows'
      : /^Android/.test(platform) ? 'Android' : /^Linux/.test(platform) ? 'Linux' : '';
    const key = typeof code === 'string' && /^[a-z][a-z0-9_]{0,60}$/.test(code)
      && Object.prototype.hasOwnProperty.call(problems, code) ? code : '';
    const area = key === 'pair_failed' || key === 'not_paired' ? 'PS5 pairing'
      : garage ? 'Vehicle editor' : pages.get(view);
    const diagnostics = [area, key && 'Error ' + key, stages.has(stage) && 'Stage ' + stage,
      milestones.has(confirmed) && 'Last confirmed ' + confirmed, summaries.get(key)].filter(Boolean).join(' · ');
    const text = ['Save Garage · zema', build, system, diagnostics].filter(Boolean).join('\n');
    const links = {...urls};
    for (const kind of ['bug','support','update']) {
      const url = new URL(urls[kind]);
      const fields = kind === 'update' ? {build} : {build, system, diagnostics};
      for (const [id, value] of Object.entries(fields)) if (value) url.searchParams.set(id, value);
      links[kind] = url.href;
    }
    return {text, links};
  }

  async function copy(report, button, ic) {
    try {
      await navigator.clipboard.writeText(report.text);
      button.innerHTML = ic('check') + 'Copied';
      button.setAttribute('aria-label', 'Safe details copied');
    } catch {
      const dialog = button.closest('#fork-feedback');
      if (!dialog) return show(report, button, ic, true, true);
      selectDetails(dialog);
    }
  }

  function selectDetails(d) {
    const box = d.querySelector('textarea');
    box.focus();
    box.select();
    d.querySelector('[role=status]').textContent = 'Details selected. Use your device’s Copy command.';
  }

  function show(report, from, ic, error, manual = false) {
    if (document.getElementById('fork-feedback')) return;
    const d = document.createElement('dialog');
    d.id = 'fork-feedback';
    d.className = 'dialog';
    d.setAttribute('aria-labelledby', 'feedback-heading');
    d.setAttribute('aria-describedby', 'feedback-info');
    // Only the form labels are translated. Keep the report and links verbatim.
    d.innerHTML = `<div class="dialog-box">
      <div class="feedback-head"><h2 id="feedback-heading" tabindex="-1">${error ? 'Report this issue' : 'Feedback &amp; support'}</h2>
      <button type="button" class="btn small quiet" aria-label="Close">${ic('x')}</button></div>
      <p class="support-lead" id="feedback-info">For zema’s unofficial fork. GitHub reports are public and require sign-in.</p>
      <div class="feedback-links"></div>
      <div class="feedback-details">
        <label for="feedback-text">Safe details</label>
        <button type="button" class="btn small quiet">${ic('copy')}Copy details</button>
        <textarea id="feedback-text" data-no-i18n dir="ltr" readonly></textarea>
        <span role="status"></span>
      </div>
      <p class="note">Paste a screenshot or attach a cleaned log in the form. Hide personal details first. Never share saves or backups. Review before submitting.</p>
      <div class="feedback-foot"><a data-known>View known issues</a><a data-chooser>All forms</a></div>
      <label class="note" hidden>Browser didn’t open? Copy this link into it.<input type="text" data-no-i18n dir="ltr" readonly></label>
    </div>`;
    const box = d.querySelector('textarea');
    box.value = report.text;
    box.rows = report.text.split('\n').length;
    const link = (a, kind) => {
      a.href = report.links[kind];
      a.target = '_blank';
      a.rel = 'noopener noreferrer';
      a.addEventListener('click', () => {
        const input = d.querySelector('input');
        input.value = a.href;
        input.parentElement.hidden = false;
      });
    };
    for (const [kind, icon, label] of [['bug','flag','Report a bug'], ['support','help','Get support'],
      ['feature','sparkles','Request a feature'], ['update','refresh','Request an update']]) {
      if (error && (kind === 'feature' || kind === 'update')) continue;
      const a = document.createElement('a');
      a.className = 'btn small' + (error && kind === 'bug' ? ' primary' : '');
      a.innerHTML = ic(icon) + label + ic('external');
      link(a, kind);
      d.querySelector('.feedback-links').append(a);
    }
    link(d.querySelector('[data-known]'), 'issues');
    link(d.querySelector('[data-chooser]'), 'chooser');
    d.querySelector('input').onclick = e => e.target.select();
    d.querySelector('.feedback-details button').onclick = e => copy(report, e.currentTarget, ic);
    d.querySelector('.feedback-head button').onclick = () => d.close();
    d.onclick = e => { if (e.target === d) d.close(); };
    d.onclose = () => {
      d.remove();
      if (from?.isConnected) from.focus({preventScroll:true});
    };
    document.body.append(d);
    d.showModal();
    box.style.height = (box.scrollHeight + 3) + 'px';
    if (manual) selectDetails(d);
    else d.querySelector('h2').focus();
  }
  window.SGForkFeedback = Object.freeze({prepare, show, copy, urls});
})();
