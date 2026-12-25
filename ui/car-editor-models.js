/* Optional local model setup for Car Editor Studio by expcodes. GPL-3.0 + NOTICE. */
(() => {
  'use strict';
  const example = !!globalThis.SG_EDITOR_EXAMPLE;
  const errors = {
    checksum: 'The downloaded ZIP did not match the expected SHA-256 checksum. Please retry.',
    mega_quota: 'MEGA transfer limit reached. Resume with Ra1nbox or try MEGA later.',
    mega_unavailable: 'MEGA could not provide this model ZIP. Choose Ra1nbox or try again later.',
    download_failed: 'Download interrupted. Resume from either source.',
    download_tls: 'The secure connection to the model server could not be verified. Check your computer’s date, time and system updates, or switch sources.',
    download_proxy: 'The configured network proxy could not be reached. Check the proxy connection, or switch sources.',
    download_dns: 'The model server’s address could not be found. Check your internet connection, or switch sources.',
    download_timeout: 'The model server did not respond in time after retrying. Try again, or switch sources.',
    download_http: 'The model server refused the download or is temporarily unavailable. Try again later, or switch sources.',
    model_source_unavailable: 'The server did not return a ZIP. Switch sources or import a local ZIP. Existing models and valid download checkpoints are kept.',
    download_client: 'The system download client could not be started. Try the other source.',
    storage_permission: 'Cannot write here. Check permissions or choose another folder.',
    storage_failed: 'The app could not write the model files. Check that the storage drive is connected and writable, then retry.',
    disk_space: 'The selected model drive needs more space. Choose another storage folder or free up space there.',
    too_large: 'This archive is larger than the supported model pack limits.',
    cancelled: 'Model setup is paused. Download checkpoints and your existing models are kept.',
    bad_zip: 'This zip could not be read. Choose an undamaged model archive.',
    no_cars: 'No complete car models were found in this archive.',
    busy: 'Another model setup is already running.',
    failed: 'The models could not be imported. You can retry or choose another archive.'
  };
  Object.assign(errors, {
    picker_unavailable: 'System picker unavailable. Use the path or folder list.',
    picker_failed: 'Could not open the system picker. Use the path or folder list.',
    picker_busy: 'Finish choosing in the open window first.',
    no_folder: 'Choose an existing folder or model ZIP.',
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
  function folderLabel(button, name, index) {
    const label = document.createElement('span'), mask = document.createElement('span');
    label.dataset.private = 'paths';
    label.textContent = name;
    mask.dataset.privateMask = 'paths';
    mask.textContent = '••• ' + (index + 1);
    button.append(label, mask);
  }

  function makeDialog() {
    if (dialog) return dialog;
    dialog = document.createElement('dialog');
    dialog.className = 'cm-dialog cm-models';
    dialog.setAttribute('aria-labelledby', 'cm-title');
    dialog.innerHTML = `<div class="cm-head"><h2 id="cm-title">Studio 3D models</h2><button type="button" class="btn small quiet" data-cm-close aria-label="Close model setup">Close</button><button type="button" class="btn small quiet" data-cm-back hidden>Back</button></div>
      <div data-cm-home>
        <div class="cm-progress" role="status" aria-live="polite"></div>
        <p class="note" data-cm-space hidden></p>
        <div class="cm-actions">
          <button type="button" class="btn primary" data-cm-download disabled>Download models</button>
          <button type="button" class="btn" data-cm-zip hidden>Download ZIP</button>
          <button type="button" class="btn quiet" data-cm-import>Import models</button>
          <button type="button" class="btn quiet" data-cm-cancel hidden>Pause setup</button>
          <button type="button" class="btn small quiet" data-cm-diagnostics hidden>Copy diagnostic information</button>
        </div>
        <div class="note cm-copy" role="status"></div>
        <details class="cm-details">
          <summary>Storage and credits</summary>
          <p class="note" data-cm-pack></p>
          <button type="button" class="btn small quiet" data-cm-cache hidden>Remove cached ZIP</button>
          <button type="button" class="btn small quiet" data-cm-discard hidden>Discard partial download</button>
          <p class="note">Car Editor Studio is maintained by <a href="https://github.com/zemabinks" target="_blank" rel="noopener">zema</a>. Originally created by <a href="https://github.com/expcodes/save-garage" target="_blank" rel="noopener">expcodes</a>. Game models and artwork remain the property of their respective owners.</p>
        </details>
      </div>
      <div data-cm-source hidden>
        <p class="note" data-cm-size></p>
        <div class="cm-choices">
          <div class="cm-provider">
            <div class="cm-provider-info"><strong>MEGA.nz</strong><small>MEGA transfer limits may apply.</small></div>
            <button type="button" class="btn small primary" data-cm-alternative aria-label="Download from MEGA.nz"><svg class="icon" aria-hidden="true"><use href="#i-download"/></svg>Download</button>
            <button type="button" class="btn small quiet" data-cm-link="manualUrl" aria-label="Copy MEGA.nz link" disabled><svg class="icon" aria-hidden="true"><use href="#i-copy"/></svg>Copy link</button>
          </div>
          <div class="cm-provider">
            <div class="cm-provider-info"><strong>Ra1nbox</strong><small>Direct from the model server.</small></div>
            <button type="button" class="btn small primary" data-cm-auto aria-label="Download from Ra1nbox"><svg class="icon" aria-hidden="true"><use href="#i-download"/></svg>Download</button>
            <button type="button" class="btn small quiet" data-cm-link="url" aria-label="Copy Ra1nbox link" disabled><svg class="icon" aria-hidden="true"><use href="#i-copy"/></svg>Copy link</button>
          </div>
        </div>
        <div class="note cm-link-status" role="status"></div>
        <div class="cm-actions"><button type="button" class="btn" data-cm-browse>Import models</button></div>
      </div>
      <div class="cm-picker" hidden></div>`;
    document.body.append(dialog);
    dialog.querySelector('[data-cm-close]').onclick = () => dialog.close();
    dialog.querySelector('[data-cm-back]').onclick = () => home(true);
    dialog.querySelector('[data-cm-download]').onclick = () => {
      if (!current.resumeBytes && current.packState === 'current') downloadTo('rainbox', false);
      else sources(false);
    };
    dialog.querySelector('[data-cm-zip]').onclick = () => sources(true);
    dialog.querySelector('[data-cm-cache]').onclick = () => {
      if (confirm('Remove the cached model ZIP? Your installed models will stay available.')) act('clear-archive');
    };
    dialog.querySelector('[data-cm-cancel]').onclick = () => act('cancel');
    dialog.querySelector('[data-cm-discard]').onclick = () => {
      if (confirm('Discard the partial download? You will need to download it again.')) act('discard');
    };
    for (const button of dialog.querySelectorAll('[data-cm-link]')) {
      button.onclick = async () => {
        const key = button.dataset.cmLink, link = current?.pack?.[key];
        if (!link) return;
        const name = key === 'manualUrl' ? 'MEGA.nz' : 'Ra1nbox';
        const note = dialog.querySelector('.cm-link-status');
        const result = document.createElement('span');
        note.replaceChildren(result);
        try {
          await navigator.clipboard.writeText(link);
          result.textContent = name + ' link copied.';
        } catch {
          if (!result.isConnected) return;
          const field = document.createElement('input');
          field.readOnly = true;
          field.value = link;
          field.setAttribute('aria-label', name + ' download link');
          result.append('Copy the selected ' + name + ' link manually.', field);
          field.select();
        }
      };
    }
    dialog.querySelector('[data-cm-diagnostics]').onclick = async () => {
      const note = dialog.querySelector('.cm-copy');
      try {
        const response = await fetch('/api/mymods/hq/diagnostics', {cache: 'no-store'});
        if (!response.ok) throw new Error();
        const text = JSON.stringify(await response.json(), null, 2);
        try { await navigator.clipboard.writeText(text); note.textContent = 'Diagnostics copied.'; }
        catch {
          const pre = document.createElement('pre'); pre.textContent = text;
          note.replaceChildren('Select and copy the diagnostics below.', pre);
        }
      } catch { note.textContent = 'Could not read diagnostics. Check that the app is running.'; }
    };
    for (const button of dialog.querySelectorAll('[data-cm-import], [data-cm-browse]')) button.onclick = () => showPicker();
    dialog.addEventListener('cancel', event => {
      if (!dialog.querySelector('[data-cm-home]').hidden) return;
      event.preventDefault(); home(true);
    });
    dialog.addEventListener('close', () => {
      home(false);
      dialog.querySelector('.cm-details').open = false;
      if (current?.state !== 'running') { clearTimeout(timer); timer = null; }
    });
    return dialog;
  }
  let returnTo, pickingImport = false;
  function home(focus) {
    dialog.querySelector('[data-cm-home]').hidden = false;
    dialog.querySelector('[data-cm-source]').hidden = true;
    dialog.querySelector('[data-cm-back]').hidden = true;
    dialog.querySelector('[data-cm-close]').hidden = false;
    const picker = dialog.querySelector('.cm-picker');
    picker.hidden = true; picker.replaceChildren();
    dialog.querySelector('#cm-title').textContent = 'Studio 3D models';
    dialog.querySelector('.cm-copy').replaceChildren();
    dialog.querySelector('.cm-link-status').replaceChildren();
    dialog.scrollTop = 0;
    if (focus && dialog.open) returnTo?.focus();
  }
  function page(element, title, trigger) {
    if (!dialog.querySelector('[data-cm-home]').hidden) returnTo = trigger;
    dialog.querySelector('[data-cm-home]').hidden = true;
    dialog.querySelector('[data-cm-source]').hidden = true;
    dialog.querySelector('[data-cm-back]').hidden = false;
    dialog.querySelector('[data-cm-close]').hidden = true;
    dialog.querySelector('#cm-title').textContent = title;
    element.hidden = false;
    dialog.scrollTop = 0;
  }
  function sources(manual) {
    const source = dialog.querySelector('[data-cm-source]'), pack = current.pack;
    page(source, 'Choose download source', dialog.querySelector(manual ? '[data-cm-zip]' : '[data-cm-download]'));
    const intent = manual ? 'Choose a drive to save the ZIP without installing.' : 'Choose a folder to download and install the models.';
    source.querySelector('[data-cm-size]').textContent = `${pack.cars} vehicles · ${bytes(pack.bytes)} ZIP. ${intent}`;
    const select = provider => {
      home(true);
      downloadTo(provider, manual);
    };
    const mega = source.querySelector('[data-cm-alternative]');
    mega.closest('.cm-provider').hidden = !pack.manualUrl;
    mega.onclick = () => select('mega');
    source.querySelector('[data-cm-auto]').onclick = () => select('rainbox');
    source.querySelector('.cm-provider:not([hidden]) > button').focus();
  }

  async function downloadTo(source, archiveOnly) {
    const destination = await chooseDestination(archiveOnly ? 'archive' : 'install');
    if (destination) act('download', {destination, source, archiveOnly});
  }

  async function chooseDestination(mode) {
    const archive = mode === 'archive', importing = mode === 'import';
    const picker = document.createElement('dialog');
    picker.className = 'cm-dialog cm-destination';
    picker.setAttribute('aria-label', 'Choose model storage');
    picker.innerHTML = `<h2>Choose model storage</h2><p>Choose a folder for the ZIP and models.</p>
      <p data-existing-library hidden>Choose another folder to keep both libraries. This library is only replaced after verification.</p>
      <form class="cm-path"><label>Folder <input type="text" autocomplete="off" spellcheck="false"></label><button class="btn small quiet">Go</button><button type="button" class="btn small quiet" data-native hidden>Browse…</button></form>
      <div class="cm-actions"><button type="button" class="btn small quiet" data-places>Drives and places</button><button type="button" class="btn small quiet" data-up>Parent folder</button><button type="button" class="btn small quiet" data-default>Use default</button></div>
      <div class="cm-folder-list" aria-label="Folders"></div><p class="note" role="status"></p><div class="cm-actions"><button class="btn primary" data-cm-confirm disabled>Install here</button><button class="btn quiet" data-back>Cancel</button></div>`;
    picker.querySelector('p').textContent = archive ? 'Choose where to save the ZIP. Your installed models will stay in place.'
      : importing ? 'Choose where to extract and keep the models. The source stays in place.'
      : 'The download, temporary files and installed models will use this drive.';
    document.body.append(picker);
    let selected = null;
    const closed = new Promise(resolve => picker.addEventListener('close', () => {
      picker.remove();
      resolve(selected);
    }, {once: true}));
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
        const view = await request('locations', {mode, path});
        if (!picker.open || turn !== serial) return;
        if (view.target && view.mode !== mode) throw new Error('outdated');
        folder = view; defaultPath = view.default || defaultPath; input.value = view.path;
        if (typeof view.nativePicker === 'boolean') nativeButton.hidden = !view.nativePicker;
        up.disabled = view.parent == null;
        const reuse = mode === 'install' && view.requiredBytes === 0;
        picker.querySelector('[data-existing-library]').hidden = archive || !current?.have?.cars || reuse;
        confirmButton.textContent = archive ? 'Save ZIP here' : importing ? 'Import here' : reuse ? 'Check and use this library' : 'Install here';
        const estimate = importing ? 'Space checked before extraction' : reuse ? 'Checking the installed pack needs no extra model storage' : `Up to ${bytes(view.requiredBytes)} needed`;
        note.textContent = view.target ? '' : view.path ? 'This location is unavailable. Reconnect the drive or choose another folder.' : 'Choose a drive or folder.';
        if (view.target) {
          const location = document.createElement('span');
          location.dataset.private = 'paths';
          location.textContent = `${archive ? 'ZIP cache' : 'Install location'}: ${archive ? view.archivePath : view.target} · `;
          note.append(location, estimate, view.freeBytes == null ? '' : ' · ' + bytes(view.freeBytes) + ' available');
        }
        for (const item of view.folders) {
          const button = document.createElement('button'); button.type = 'button'; button.className = 'btn small quiet';
          folderLabel(button, item.name, list.childElementCount); button.onclick = () => browse(item.path); list.append(button);
        }
        confirmButton.disabled = !view.target || (archive && !view.archivePath);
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
      selected = folder.path; picker.close();
    };
    await browse();
    if (picker.open && folder?.nativePicker) await pickFolder();
    return closed;
  }
  function showPicker() {
    const picker = dialog.querySelector('.cm-picker');
    page(picker, 'Import models', dialog.querySelector('[data-cm-import]'));
    picker.innerHTML = `<div class="cm-actions" data-cm-native hidden>
        <button type="button" class="btn primary" data-cm-file>Choose ZIP</button>
        <button type="button" class="btn" data-cm-folder>Choose folder</button>
      </div>
      <form><label>Folder or ZIP path<input type="text" aria-label="Folder or ZIP file on this computer" autocomplete="off" spellcheck="false" dir="ltr"></label>
        <button class="btn small quiet" type="submit">Open</button></form>
      <p class="note" role="status"></p><div data-cm-results></div>`;
    const input = picker.querySelector('input'), note = picker.querySelector('[role=status]');
    const native = picker.querySelector('[data-cm-native]'), results = picker.querySelector('[data-cm-results]');
    const bridge = globalThis.webkit?.messageHandlers?.modelFolder;
    native.hidden = !(current?.nativePicker || bridge);
    let serial = 0;
    const valid = turn => input.isConnected && turn === serial;
    input.oninput = () => {
      ++serial; results.replaceChildren();
      note.textContent = 'Press Enter to check this path.';
    };
    picker.querySelector('form').onsubmit = event => {
      event.preventDefault();
      browse(input.value.trim());
    };
    async function select(kind) {
      if (pickingImport) { note.textContent = errors.picker_busy; return; }
      pickingImport = true;
      const turn = ++serial;
      for (const button of native.children) button.disabled = true;
      note.textContent = kind === 'zip' ? 'Choose a ZIP in the file window.' : 'Choose a folder in the file window.';
      try {
        const chosen = bridge ? await bridge.postMessage({kind, path: ''}) : await request('pick-folder', {kind});
        if (!valid(turn)) return;
        if (chosen.path) await browse(chosen.path);
        else if (!results.childElementCount) await browse(input.value);
        else note.textContent = 'Selection cancelled.';
      } catch (error) {
        if (valid(turn)) { note.textContent = errors[error.message] || errors.picker_failed; input.focus(); }
      } finally {
        pickingImport = false;
        for (const button of native.children) button.disabled = false;
      }
    }
    const file = picker.querySelector('[data-cm-file]');
    file.onclick = () => select('zip');
    picker.querySelector('[data-cm-folder]').onclick = () => select('folder');
    async function browse(path) {
      const turn = ++serial;
      input.value = path;
      results.replaceChildren();
      note.textContent = 'Checking folders and model files…';
      let result;
      try { result = await request('ls', {path}); }
      catch (error) {
        if (valid(turn)) note.textContent = errors[error.message] || 'Could not open this folder or ZIP.';
        return;
      }
      if (!valid(turn)) return;
      input.value = result.path;
      const found = result.found?.cars;
      note.textContent = found ? `${found} vehicles found` : result.zip ? 'No complete vehicles in this ZIP.' : 'Select a model ZIP or folder.';
      const take = document.createElement('button');
      take.type = 'button'; take.className = 'btn primary';
      take.textContent = result.zip ? 'Import this ZIP' : 'Import this folder'; take.disabled = !found;
      take.hidden = !found && !result.zip;
      take.onclick = async () => {
        // Cancelling a second picker leaves the previous preview valid.
        if (!take.isConnected || input.value !== result.path || pickingImport) return;
        take.disabled = true;
        const destination = await chooseDestination('import');
        if (!take.isConnected || input.value !== result.path) return;
        take.disabled = false;
        if (!destination) return;
        home(false);
        dialog.querySelector('[data-cm-close]').focus();
        await act('import', {path: result.path, destination});
      };
      const list = document.createElement('div'); list.className = 'cm-folder-list';
      const add = (name, value, parent = false) => {
        const button = document.createElement('button');
        button.type = 'button'; button.className = 'btn small quiet';
        if (parent) button.textContent = name;
        else folderLabel(button, name, list.childElementCount);
        button.onclick = () => browse(value); list.append(button);
      };
      if (result.parent !== null) add('Parent folder', result.parent || '', true);
      for (const entry of [...(result.zips || []), ...(result.folders || [])]) add(entry.name, entry.path);
      results.append(take, list);
      if (found) take.focus();
    }
    (native.hidden ? input : file).focus();
    browse('');
  }

  function paint() {
    const j = current || {}, running = j.state === 'running';
    const update = j.packState === 'update';
    document.documentElement.toggleAttribute('data-mm-installed', !!j.have?.cars);
    const label = update ? '3D models · update available' : j.ready || j.packState === 'local' ? '3D models · installed' : '3D models';
    document.querySelectorAll('[data-cm-open]').forEach(button => button.textContent = label);
    if (!dialog) return;
    for (const button of dialog.querySelectorAll('[data-cm-link]')) {
      button.disabled = !j.pack?.[button.dataset.cmLink];
    }
    const idle = !failure && !running && !['error', 'cancelled'].includes(j.state);
    const installed = j.packState === 'current' && j.ready;
    const space = dialog.querySelector('[data-cm-space]');
    space.hidden = !idle || installed || !j.pack;
    if (j.pack) {
      space.textContent = `${bytes(j.pack.bytes)} download · ${bytes(j.pack.requiredBytes)} free for a new install`;
      const counts = j.have?.cars ? `${j.have.files.toLocaleString()} files installed. ` : '';
      dialog.querySelector('[data-cm-pack]').textContent = counts + `${bytes(j.pack.bytes)} ZIP · ${bytes(j.pack.expanded)} extracted`;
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
    else if (!current) line.textContent = 'Checking your model library…';
    else if (j.stage === 'cached' && j.archivePath && j.cachedArchive) line.textContent = `Verified ZIP saved to ${j.archivePath}`;
    else if (update) line.textContent = `Update available · ${j.have.cars} vehicles installed`;
    else if (j.packState === 'local') line.textContent = `Local library · ${j.have.cars} vehicles`;
    else if (j.ready) line.textContent = `Installed · ${j.have.cars} vehicles ready`;
    else line.textContent = `Models, rims and parts for ${j.pack.cars} vehicles`;
    message.classList.toggle('cm-ready', !!(idle && installed));
    message.prepend(line);
    const code = failure || (j.state === 'error' ? j.error : '');
    if (errors[code]) { const detail = document.createElement('p'); detail.className = 'note'; detail.textContent = `Error code: ${code}`; message.append(detail); }
    const download = dialog.querySelector('[data-cm-download]');
    dialog.querySelector('[data-cm-cache]').hidden = running || !j.cachedArchive;
    download.hidden = running;
    download.disabled = running || !j.pack || failure === 'outdated';
    download.textContent = j.resumeBytes ? 'Resume download' : update ? 'Update models' : installed ? 'Check and repair' : 'Download models';
    const zip = dialog.querySelector('[data-cm-zip]');
    zip.hidden = running || !j.pack || !(installed || j.resumeBytes || j.state === 'error');
    const imports = dialog.querySelector('[data-cm-import]');
    imports.hidden = running;
    imports.disabled = !current || failure === 'outdated';
    if (running && dialog.querySelector('[data-cm-home]').hidden) home(false);
    dialog.querySelector('[data-cm-cancel]').hidden = !running;
    dialog.querySelector('[data-cm-discard]').hidden = running || !j.resumeBytes;
    dialog.querySelector('[data-cm-diagnostics]').hidden = !(failure || j.state === 'error');
    if (j.storage?.requiredBytes && (code || j.stage === 'preflight')) { const storage = document.createElement('p'); storage.className = 'note'; storage.textContent = `Storage required now: ${bytes(j.storage.requiredBytes)} · Available: ${bytes(j.storage.freeBytes)}`; message.append(storage); }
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
      if ((wasRunning || action === 'download' || action === 'import') && j.state === 'done' && j.stage !== 'cached' && j.ready) {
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
  globalThis.SG_CAR_MODELS = {open, chooseDestination};
  const controls = document.querySelector('#mast .nav-foot');
  if (controls) {
    const button = document.createElement('button'); button.type = 'button'; button.className = 'mast-pill';
    button.dataset.cmOpen = ''; button.textContent = '3D models'; button.addEventListener('click', open); controls.prepend(button);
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
