/* Optional local model setup for Car Editor Studio by expcodes. GPL-3.0 + NOTICE. */
(() => {
  'use strict';
  const example = !!globalThis.SG_EDITOR_EXAMPLE;
  const errors = {
    checksum: 'The downloaded ZIP did not match the expected SHA-256 checksum. Please retry.',
    download_failed: 'The model download could not finish. Check your connection and try again.',
    download_tls: 'The secure connection to the model server could not be verified. Check your computer’s date, time and system updates, or download the zip in your browser and import it below.',
    download_proxy: 'The configured network proxy could not be reached. Check the proxy connection, or download the zip in your browser and import it below.',
    download_dns: 'The model server’s address could not be found. Check your internet connection, or download the zip in your browser and import it below.',
    download_timeout: 'The model server did not respond in time after retrying. Try again, or download the zip in your browser and import it below.',
    download_http: 'The model server refused the download or is temporarily unavailable. Try again later, or download the zip in your browser and import it below.',
    model_source_unavailable: 'The model host returned a web page instead of the model ZIP. The download link may be temporarily disabled. Try again after the host restores access, or import a ZIP you already have. Existing models and valid download checkpoints are kept.',
    download_client: 'The system download client could not be started. Download the zip in your browser and import it below.',
    storage_permission: 'The app could not write to its model storage folder. Check the folder’s write permissions and any security-software notification, then retry.',
    storage_failed: 'The app could not write the model files. Check that the storage drive is connected and writable, then retry.',
    disk_space: 'There is not enough free space for this model pack. Free some space and try again.',
    too_large: 'This archive is larger than the supported model pack limits.',
    cancelled: 'Model setup is paused. Download checkpoints and your existing models are kept.',
    bad_zip: 'This zip could not be read. Choose an undamaged model archive.',
    no_cars: 'No complete car models were found in this archive.',
    busy: 'Another model setup is already running.',
    failed: 'The models could not be imported. You can retry or choose another archive.'
  };
  Object.assign(errors, {
    picker_unavailable: 'The system folder picker is unavailable. Use the folders or path field below.',
    picker_failed: 'The system folder picker could not open. Use the folders or path field below.',
    picker_busy: 'A folder picker is already open. Finish choosing a folder in that window.',
    no_folder: 'Choose an existing folder on this computer.',
    cant_read: 'This folder could not be opened. Choose a readable folder.',
    folder_in_use: 'This folder contains another library. Choose another location.',
    location_missing: 'Reconnect the drive containing your model library or choose another folder.',
    paused: 'Model setup is paused. Verified download checkpoints are kept for Resume.',
    index_failed: 'The app could not finish building the customization lists. Retry the installation.',
    incomplete: 'The model files or customization lists are incomplete. Retry to repair the installation.',
    download_protocol: 'The server returned an unexpected download response. Retry to obtain a fresh connection.',
    download_range: 'The server returned an incorrect resume offset. The app could not safely continue.',
    download_changed: 'The remote model file changed. No unchecked models were installed. Please retry later.',
    download_partial: 'The saved download checkpoint could not be read. Discard the partial download and retry.',
    outdated: 'An older app instance is answering this page. Close older running builds, open the updated application and reload this page.'
  });
  const bytes = n => `${(Math.max(0, n || 0) / 1024 ** 3).toFixed(2)} GiB`;
  let dialog, timer, current = null, failure = '', lastProgress = '', changedAt = Date.now();
  const stages = {preflight: 'Checking storage and permissions', 'resume-check': 'Checking the saved download', download: 'Downloading Car Editor Studio models', retry: 'Connection interrupted · resuming shortly', verify: 'Verifying archive', scan: 'Checking model archive', extract: 'Extracting and importing models', files: 'Importing vehicle assets', index: 'Preparing parts and customization lists', check: 'Checking installation completeness', publish: 'Finishing installation'};
  const request = async (action, data = {}) => {
    const response = await fetch('/api/mymods/hq' + (action ? '/' + action : ''), {
      ...(action ? {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(data)} : {}), cache: 'no-store'
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || 'failed');
    if (!action && result.installerProtocol !== 4) throw new Error('outdated');
    return result;
  };
  function makeDialog() {
    if (dialog) return dialog;
    dialog = document.createElement('dialog');
    dialog.className = 'cm-dialog';
    dialog.setAttribute('aria-labelledby', 'cm-title');
    dialog.innerHTML = `<div class="cm-head"><h2 id="cm-title">Car Editor Studio models</h2><button type="button" class="btn small quiet" data-cm-close aria-label="Close model setup">Close</button></div>
      <p data-cm-pack></p>
      <p class="note" data-cm-space></p>
      <div class="cm-progress" role="status" aria-live="polite"></div>
      <div class="cm-actions"><button type="button" class="btn primary" data-cm-download>Download and install models</button><button type="button" class="btn quiet" data-cm-cache hidden>Remove cached zip</button><button type="button" class="btn quiet" data-cm-import>Import an existing zip or folder</button><button type="button" class="btn quiet" data-cm-cancel hidden>Pause setup</button><button type="button" class="btn quiet" data-cm-discard hidden>Discard partial download</button><button type="button" class="btn quiet" data-cm-diagnostics hidden>Copy diagnostic information</button></div><p class="note cm-copy" role="status"></p>
      <p class="note" data-cm-source hidden>You can also <a data-cm-rainbox target="_blank" rel="noopener">download the model ZIP from Rainbox</a><span data-cm-alternative hidden> or <a target="_blank" rel="noopener">MEGA</a></span> and choose Import an existing zip or folder.</p>
      <p class="note">Car Editor Studio by <a href="https://github.com/expcodes/save-garage" target="_blank" rel="noopener">expcodes</a>. Game models and artwork remain the property of their respective owners.</p>`;
    document.body.append(dialog);
    dialog.querySelector('[data-cm-close]').addEventListener('click', () => dialog.close());
    dialog.querySelector('[data-cm-download]').addEventListener('click', chooseDestination);
    dialog.querySelector('[data-cm-cache]').addEventListener('click', () => {
      if (confirm('Remove the cached model zip? Your installed models will stay available.')) act('clear-archive');
    });
    dialog.querySelector('[data-cm-cancel]').addEventListener('click', () => act('cancel'));
    dialog.querySelector('[data-cm-discard]').addEventListener('click', () => act('discard'));
    dialog.querySelector('[data-cm-diagnostics]').addEventListener('click', async () => {
      const note = dialog.querySelector('.cm-copy');
      try { const data = await fetch('/api/mymods/hq/diagnostics', {cache: 'no-store'}).then(r => r.json()); await navigator.clipboard.writeText(JSON.stringify(data, null, 2)); note.textContent = 'Diagnostic information copied. It contains no save data, account details, private paths or credentials.'; }
      catch { note.textContent = 'Could not copy automatically. Select and copy the diagnostic text below.'; const pre = document.createElement('pre'); try { pre.textContent = JSON.stringify(await fetch('/api/mymods/hq/diagnostics').then(r => r.json()), null, 2); note.after(pre); } catch { note.textContent = 'Could not read diagnostics. Check that the application is still running.'; } }
    });
    dialog.querySelector('[data-cm-import]').addEventListener('click', () => {
      showPicker();
    });
    dialog.addEventListener('close', () => { if (current?.state !== 'running') { clearTimeout(timer); timer = null; } });
    return dialog;
  }
  async function chooseDestination() {
    const picker = document.createElement('dialog');
    picker.className = 'cm-dialog cm-destination';
    picker.setAttribute('aria-label', 'Choose model storage');
    picker.innerHTML = `<h2>Choose model storage</h2><p>The downloaded ZIP and installed models will stay in this folder on the computer running the app.</p>
      <p data-existing-library hidden>Installing in your current library replaces its model files after verification. Choose another folder to keep both libraries. Your Studio presets are available in either location.</p>
      <form class="cm-path"><label>Folder <input type="text" autocomplete="off" spellcheck="false"></label><button class="btn small quiet">Go</button><button type="button" class="btn small quiet" data-native hidden>Browse…</button></form>
      <div class="cm-actions"><button type="button" class="btn small quiet" data-places>Drives and places</button><button type="button" class="btn small quiet" data-up>Parent folder</button><button type="button" class="btn small quiet" data-default>Use default</button></div>
      <div class="cm-folder-list" aria-label="Folders"></div><p class="note" role="status"></p><div class="cm-actions"><button class="btn primary" data-cm-confirm disabled>Install here</button><button class="btn quiet" data-back>Cancel</button></div>`;
    document.body.append(picker);
    picker.addEventListener('close', () => picker.remove(), {once: true});
    picker.showModal();
    const input = picker.querySelector('input'), note = picker.querySelector('[role=status]');
    const confirmButton = picker.querySelector('[data-cm-confirm]'), up = picker.querySelector('[data-up]');
    const nativeButton = picker.querySelector('[data-native]');
    let folder, defaultPath, serial = 0, picking = false;
    async function browse(path) {
      const turn = ++serial;
      folder = null; confirmButton.disabled = true; up.disabled = true;
      const list = picker.querySelector('.cm-folder-list'); list.replaceChildren();
      note.textContent = 'Reading folders…';
      try {
        const view = await request('locations', path === undefined ? {} : {path});
        if (!picker.open || turn !== serial) return;
        folder = view; defaultPath = view.default || defaultPath; input.value = view.path;
        if (typeof view.nativePicker === 'boolean') nativeButton.hidden = !view.nativePicker;
        up.disabled = view.parent == null;
        const reuse = view.requiredBytes === 0;
        picker.querySelector('[data-existing-library]').hidden = !current?.have?.cars || reuse;
        confirmButton.textContent = reuse ? 'Check and use this library' : 'Install here';
        const estimate = reuse ? 'Checking the installed pack needs no extra model storage' : `Up to ${bytes(view.requiredBytes)} needed`;
        note.textContent = view.target ? `Install location: ${view.target} · ${estimate}${view.freeBytes == null ? '' : ' · ' + bytes(view.freeBytes) + ' available'}` : view.path ? 'This location is unavailable. Reconnect the drive or choose another folder.' : 'Choose a drive or folder.';
        for (const item of view.folders) {
          const button = document.createElement('button'); button.type = 'button'; button.className = 'btn small quiet';
          button.textContent = item.name; button.onclick = () => browse(item.path); list.append(button);
        }
        confirmButton.disabled = !view.target;
      } catch (error) {
        if (turn === serial) note.textContent = errors[error.message] || 'Could not open this folder.';
      }
    }
    async function pickFolder() {
      if (picking) return;
      picking = true; nativeButton.disabled = true;
      const previous = input.value;
      const turn = ++serial;
      confirmButton.disabled = true;
      try {
        const bridge = globalThis.webkit?.messageHandlers?.modelFolder;
        const chosen = bridge ? await bridge.postMessage({path: previous}) : await request('pick-folder', {path: previous});
        if (!picker.open || turn !== serial) return;
        await browse(chosen.path || previous);
      } catch (error) {
        if (picker.open && turn === serial) {
          await browse(previous);
          note.textContent = errors[error.message] || errors.picker_failed;
        }
      } finally { picking = false; nativeButton.disabled = false; }
    }
    nativeButton.onclick = pickFolder;
    input.oninput = () => { ++serial; confirmButton.disabled = true; };
    picker.querySelector('form').onsubmit = event => { event.preventDefault(); browse(input.value); };
    picker.querySelector('[data-back]').onclick = () => picker.close();
    picker.querySelector('[data-default]').onclick = () => browse(defaultPath);
    picker.querySelector('[data-places]').onclick = () => browse('');
    up.onclick = () => browse(folder.parent);
    confirmButton.onclick = () => {
      if (!folder?.target || input.value !== folder.path) return;
      const destination = folder.path; picker.close(); act('download', {destination});
    };
    await browse();
    if (picker.open && folder?.nativePicker) await pickFolder();
  }
  async function showPicker(path = '') {
    makeDialog();
    let picker = dialog.querySelector('.cm-picker');
    if (!picker) { picker = document.createElement('section'); picker.className = 'cm-picker'; dialog.querySelector('.cm-actions').after(picker); }
    picker.hidden = false;
    picker.replaceChildren();
    const form = document.createElement('form'), label = document.createElement('label'), input = document.createElement('input'), go = document.createElement('button');
    label.textContent = 'Folder or zip file on this computer';
    input.type = 'text'; input.value = path; input.setAttribute('aria-label', 'Folder or zip file on this computer');
    input.autocomplete = 'off'; input.spellcheck = false;
    go.type = 'submit'; go.className = 'btn small quiet'; go.textContent = 'Open';
    label.append(input); form.append(label, go); picker.append(form);
    form.addEventListener('submit', event => { event.preventDefault(); showPicker(input.value); });
    const note = document.createElement('p'), results = document.createElement('div');
    note.setAttribute('role', 'status');
    note.textContent = 'Looking for folders and model archives…';
    picker.append(note, results);
    input.addEventListener('input', () => {
      results.replaceChildren();
      note.textContent = 'Choose Open to check this folder or zip.';
    });
    input.focus();
    let result;
    try { result = await request('ls', {path}); }
    catch (error) {
      if (input.value === path) note.textContent = errors[error.message] || 'That folder or archive could not be opened.';
      return;
    }
    if (!input.isConnected || input.value !== path) return;
    input.value = result.path;
    note.textContent = result.found?.cars ? `${result.found.cars} complete cars · ${result.found.files} model and metadata files found.` : 'Choose the folder or zip that contains the car models.';
    const list = document.createElement('div'); list.className = 'cm-folder-list';
    const add = (name, value) => { const button = document.createElement('button'); button.type = 'button'; button.className = 'btn small quiet'; button.textContent = name; button.addEventListener('click', () => showPicker(value)); list.append(button); };
    if (result.parent !== null) add('Parent folder', result.parent || '');
    for (const entry of [...(result.folders || []), ...(result.zips || [])]) add(entry.name, entry.path);
    const take = document.createElement('button'); take.type = 'button'; take.className = 'btn primary'; take.textContent = result.zip ? 'Import this zip' : 'Import this folder'; take.disabled = !result.found?.cars;
    take.addEventListener('click', async () => {
      if (input.value !== result.path) return;
      take.disabled = true;
      if (await act('import', {path: result.path})) picker.hidden = true;
      else take.disabled = false;
    });
    results.append(list, take);
  }
  function paint() {
    const j = current || {}, running = j.state === 'running';
    const update = j.packState === 'update';
    document.documentElement.toggleAttribute('data-mm-installed', !!j.have?.cars);
    const label = update ? '3D models · update available' : j.ready || j.packState === 'local' ? '3D models · installed' : '3D models';
    document.querySelectorAll('[data-cm-open]').forEach(button => button.textContent = label);
    if (!dialog) return;
    if (j.pack) {
      dialog.querySelector('[data-cm-pack]').textContent = `Optional models, parts, rims, tyres and textures for ${j.pack.cars} vehicles.`;
      dialog.querySelector('[data-cm-space]').textContent = `${bytes(j.pack.bytes)} download and ${bytes(j.pack.expanded)} extracted. A fresh installation requires ${bytes(j.pack.requiredBytes)} free. Choose a folder to see the estimate for your drive.`;
      const source = dialog.querySelector('[data-cm-source]');
      source.querySelector('[data-cm-rainbox]').href = j.pack.url;
      const alternative = source.querySelector('[data-cm-alternative]');
      if (j.pack.manualUrl) alternative.querySelector('a').href = j.pack.manualUrl;
      alternative.hidden = !j.pack.manualUrl;
      source.hidden = false;
    }
    const message = dialog.querySelector('.cm-progress');
    message.replaceChildren();
    const line = document.createElement('p');
    if (failure) line.textContent = errors[failure] || errors.failed;
    else if (running) {
      const percent = j.total > 0 ? Math.min(100, 100 * (j.done || 0) / j.total) : 0;
      const byteStage = ['download', 'verify', 'resume-check', 'retry'].includes(j.stage);
      line.textContent = (stages[j.stage] || 'Preparing models') + (j.total ? ` · ${byteStage ? `${bytes(j.done)} / ${bytes(j.total)}` : `${j.done || 0} / ${j.total}`} — ${percent.toFixed(1)}%` : '');
      if (j.stage === 'download' && j.speed > 0) {
        const speed = document.createElement('p'); speed.className = 'note';
        const seconds = (j.total - j.done) / j.speed;
        speed.textContent = `Download speed: ${(j.speed / 1e6).toFixed(2)} MB/s` + (seconds >= 1 && seconds < 86400 ? ` · About ${Math.ceil(seconds / 60)} min remaining` : '');
        message.append(speed);
      }
      const fingerprint = `${j.stage}:${j.done}`;
      if (fingerprint !== lastProgress) { lastProgress = fingerprint; changedAt = Date.now(); }
      if (Date.now() - changedAt > 15000) { const wait = document.createElement('p'); wait.className = 'note'; wait.textContent = j.stage === 'download' ? 'Waiting for more data. Temporary connection failures are retried automatically; your download checkpoints are kept.' : 'This stage is still running. You can close this dialog and return to check its progress.'; message.append(wait); }
      const progress = document.createElement('progress'); progress.max = Math.max(1, j.total || 1); progress.value = j.done || 0;
      progress.setAttribute('aria-label', stages[j.stage] || 'Model setup'); message.append(progress);
    } else if (j.state === 'error' || j.state === 'cancelled') line.textContent = errors[j.error] || errors.failed;
    else if (update) line.textContent = `An updated model pack is available. You can use the ${j.have.cars} cars in your current library while it downloads.`;
    else if (j.packState === 'local') line.textContent = `Your local library contains ${j.have.cars} cars and ${j.have.files} model and metadata files. You can also install the verified pack.`;
    else if (j.ready) line.textContent = `Installation complete. ${j.have.cars} cars ready · ${j.have.files} model and metadata files installed. Car Editor Studio is ready to use.`;
    else line.textContent = 'Models are optional. You can keep using Save Garage and install them later.';
    message.prepend(line);
    const code = failure || (j.state === 'error' ? j.error : '');
    if (errors[code]) { const detail = document.createElement('p'); detail.className = 'note'; detail.textContent = `Error code: ${code}`; message.append(detail); }
    const download = dialog.querySelector('[data-cm-download]');
    dialog.querySelector('[data-cm-cache]').hidden = running || !j.cachedArchive;
    download.disabled = running || !current || failure === 'outdated';
    download.textContent = j.resumeBytes ? 'Resume download and install models' : update ? 'Update model pack' : j.packState === 'current' ? 'Check and repair model pack' : 'Download and install models';
    dialog.querySelector('[data-cm-import]').disabled = running;
    dialog.querySelector('[data-cm-cancel]').hidden = !running;
    dialog.querySelector('[data-cm-discard]').hidden = running || !j.resumeBytes;
    dialog.querySelector('[data-cm-diagnostics]').hidden = !(failure || j.state === 'error');
    if (j.storage?.requiredBytes) { const storage = document.createElement('p'); storage.className = 'note'; storage.textContent = `Storage required now: ${bytes(j.storage.requiredBytes)} · Available: ${bytes(j.storage.freeBytes)}`; message.append(storage); }
  }
  // Startup and the dialog share one library check. A new action supersedes any
  // outstanding status response so a slow scan cannot undo a cancel or import.
  let pending = null;
  function poll() {
    return pending || act();
  }
  function act(action, data = {}) {
    clearTimeout(timer);
    const wasRunning = current?.state === 'running';
    const task = request(action, data).then(j => {
      if (pending !== task) return;
      current = j;
      failure = '';
      if ((wasRunning || action === 'download' || action === 'import') && j.state === 'done' && j.ready) {
        globalThis.dispatchEvent(new CustomEvent('sg-car-models-installed'));
      }
      return j;
    }, error => {
      if (pending === task) failure = error.message;
    }).finally(() => {
      if (pending !== task) return;
      pending = null;
      paint();
      if (current?.state === 'running') timer = setTimeout(poll, action ? 500 : 700);
    });
    pending = task;
    return task;
  }
  async function open(refresh = true) {
    if (example) {
      if (parent !== window) parent.postMessage({type: 'sg-model-installer-open'}, location.origin);
      else window.open(location.origin + '/?model-setup=1', '_blank', 'noopener');
      return;
    }
    makeDialog();
    if (!dialog.open) dialog.showModal();
    paint();
    if (refresh) await poll();
  }
  globalThis.SG_CAR_MODELS = {open};
  const mast = document.querySelector('.mast-side');
  if (mast) {
    const button = document.createElement('button'); button.type = 'button'; button.className = 'mast-pill';
    button.dataset.cmOpen = ''; button.textContent = '3D models'; button.addEventListener('click', open); mast.prepend(button);
  }
  if (example) {
    window.addEventListener('message', event => { if (event.source === parent && event.origin === location.origin && event.data?.type === 'sg-models-installed') globalThis.dispatchEvent(new CustomEvent('sg-car-models-installed')); });
    return;
  }
  // Offer setup once per browser, without requiring a save, sign-in or console connection.
  const offerSetup = () => {
    if (document.documentElement.dataset.editorLoadFailed) return;
    poll().then(j => {
      if (!j || dialog) return;
      let offered = false; try { offered = localStorage.getItem('sg-car-models-offered') === '1'; } catch { offered = true; }
      // A slow library check must not interrupt typing or cover another dialog.
      const explicit = new URLSearchParams(location.search).get('model-setup') === '1';
      if (explicit || (!j.have?.cars && !offered && document.activeElement === document.body && !document.querySelector('dialog[open]'))) {
        try { localStorage.setItem('sg-car-models-offered', '1'); } catch { /* setup remains available in the header */ }
        open(false);
      }
    }).catch(() => { /* the 3D models button remains available to retry */ });
  };
  if (document.readyState === 'complete') offerSetup();
  else window.addEventListener('DOMContentLoaded', offerSetup, {once: true});
})();
