/* Optional local model setup for Car Editor Studio by expcodes. GPL-3.0 + NOTICE. */
(() => {
  'use strict';
  const example = !!globalThis.SG_EDITOR_EXAMPLE;
  const errors = {
    checksum: 'The download did not match the release checksum. No models were installed. Please retry.',
    download_failed: 'The model download could not finish. Check your connection and try again.',
    download_tls: 'The secure connection to the model server could not be verified. Check your computer’s date, time and system updates, or download the zip in your browser and import it below.',
    download_proxy: 'The configured network proxy could not be reached. Check the proxy connection, or download the zip in your browser and import it below.',
    download_dns: 'The model server’s address could not be found. Check your internet connection, or download the zip in your browser and import it below.',
    download_timeout: 'The model server did not respond in time after retrying. Try again, or download the zip in your browser and import it below.',
    download_http: 'The model server refused the download or is temporarily unavailable. Try again later, or download the zip in your browser and import it below.',
    download_client: 'The system download client could not be started. Download the zip in your browser and import it below.',
    storage_permission: 'The app could not write to its model storage folder. Check the folder’s write permissions and any security-software notification, then retry.',
    storage_failed: 'The app could not write the model files. Check that the storage drive is connected and writable, then retry.',
    disk_space: 'There is not enough free space for this model pack. Free some space and try again.',
    too_large: 'This archive is larger than the supported model pack limits.',
    cancelled: 'Model setup was cancelled. Your saves and existing models are unchanged.',
    bad_zip: 'This zip could not be read. Choose an undamaged model archive.',
    no_cars: 'No complete car models were found in this archive.',
    busy: 'Another model setup is already running.',
    failed: 'The models could not be imported. You can retry or choose another archive.'
  };
  const bytes = n => `${(Math.max(0, n || 0) / 1024 ** 3).toFixed(2)} GiB`;
  let dialog, timer, current = null, failure = '';
  const request = async (action, data = {}) => {
    const response = await fetch('/api/mymods/hq' + (action ? '/' + action : ''), {
      ...(action ? {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(data)} : {}), cache: 'no-store'
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || 'failed');
    return result;
  };
  function makeDialog() {
    if (dialog) return dialog;
    dialog = document.createElement('dialog');
    dialog.className = 'cm-dialog';
    dialog.setAttribute('aria-labelledby', 'cm-title');
    dialog.innerHTML = `<div class="cm-head"><h2 id="cm-title">Car Editor Studio models</h2><button type="button" class="btn small quiet" data-cm-close aria-label="Close model setup">Close</button></div>
      <p>Optional pack with about 3,500 car and part models, including rims and tyres. It unlocks the studio’s full parts lists, fitment, rim offset and handling options.</p>
      <p class="note">1.93 GiB download. Extracted models need additional space. Models stay on this computer; your saves are not read or changed.</p>
      <div class="cm-progress" role="status" aria-live="polite"></div>
      <div class="cm-actions"><button type="button" class="btn primary" data-cm-download>Download and install models</button><button type="button" class="btn quiet" data-cm-import>Import an existing zip or folder</button><button type="button" class="btn quiet" data-cm-cancel hidden>Cancel setup</button></div>
      <p class="note">If the in-app download is unavailable, <a href="https://github.com/expcodes/save-garage/releases/download/v1.56.0-mymods.3/mm-hq.zip" target="_blank" rel="noopener">download mm-hq.zip in your browser</a>, then choose Import an existing zip or folder above.</p>
      <p class="note">Car Editor Studio by <a href="https://github.com/expcodes/save-garage" target="_blank" rel="noopener">expcodes</a>. <a href="https://github.com/expcodes/save-garage/releases/tag/v1.56.0-mymods.3" target="_blank" rel="noopener">Model pack release</a>. Game models and artwork remain the property of their respective owners.</p>`;
    document.body.append(dialog);
    dialog.querySelector('[data-cm-close]').addEventListener('click', () => dialog.close());
    dialog.querySelector('[data-cm-download]').addEventListener('click', () => act('download'));
    dialog.querySelector('[data-cm-cancel]').addEventListener('click', () => act('cancel'));
    dialog.querySelector('[data-cm-import]').addEventListener('click', () => {
      showPicker();
    });
    dialog.addEventListener('close', () => { if (current?.state !== 'running') { clearTimeout(timer); timer = null; } });
    return dialog;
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
    const note = document.createElement('p'); note.textContent = 'Looking for folders and model archives…'; picker.append(note);
    let result;
    try { result = await request('ls', {path}); }
    catch (error) { note.textContent = errors[error.message] || 'That folder or archive could not be opened.'; return; }
    input.value = result.path;
    note.textContent = result.found?.cars ? `${result.found.cars} complete cars · ${result.found.files} model and metadata files found.` : 'Choose the folder or zip that contains the car models.';
    const list = document.createElement('div'); list.className = 'cm-folder-list';
    const add = (name, value) => { const button = document.createElement('button'); button.type = 'button'; button.className = 'btn small quiet'; button.textContent = name; button.addEventListener('click', () => showPicker(value)); list.append(button); };
    if (result.parent !== null) add('Parent folder', result.parent || '');
    for (const entry of [...(result.folders || []), ...(result.zips || [])]) add(entry.name, entry.path);
    picker.append(list);
    const take = document.createElement('button'); take.type = 'button'; take.className = 'btn primary'; take.textContent = result.zip ? 'Import this zip' : 'Import this folder'; take.disabled = !result.found?.cars;
    take.addEventListener('click', async () => {
      take.disabled = true; failure = '';
      try { current = await request('import', {path: result.path}); picker.hidden = true; }
      catch (error) { failure = error.message; }
      paint(); if (current?.state === 'running') { clearTimeout(timer); timer = setTimeout(poll, 500); }
    });
    picker.append(take);
  }
  function paint() {
    const j = current || {}, running = j.state === 'running';
    document.querySelectorAll('[data-cm-open]').forEach(button => button.textContent = j.have?.cars ? '3D models · installed' : '3D models');
    if (!dialog) return;
    const message = dialog.querySelector('.cm-progress');
    message.replaceChildren();
    const line = document.createElement('p');
    if (example) line.textContent = 'Leave the editor preview to install models using the 3D models button in the main window. The preview can use models already installed on this computer.';
    else if (failure) line.textContent = errors[failure] || errors.failed;
    else if (running) {
      const stages = {download: 'Downloading models', retry: 'Connection interrupted · retrying download', verify: 'Checking the download', scan: 'Checking model files', files: 'Importing models', index: 'Preparing parts and fitment lists'};
      line.textContent = (stages[j.stage] || 'Preparing models') + (j.stage === 'download' || j.stage === 'verify' ? ` · ${bytes(j.done)} / ${bytes(j.total)}` : ` · ${j.done || 0} / ${j.total || 0}`);
      const progress = document.createElement('progress'); progress.max = Math.max(1, j.total || 1); progress.value = j.done || 0;
      progress.setAttribute('aria-label', stages[j.stage] || 'Model setup'); message.append(progress);
    } else if (j.state === 'error' || j.state === 'cancelled') line.textContent = errors[j.error] || errors.failed;
    else if (j.have?.cars) line.textContent = `${j.have.cars} cars ready · ${j.have.files} model and metadata files installed. Car Editor Studio is ready to use.`;
    else line.textContent = 'Models are optional. You can keep using Save Garage and install them later.';
    message.prepend(line);
    const code = failure || (j.state === 'error' ? j.error : '');
    if (errors[code]) { const detail = document.createElement('p'); detail.className = 'note'; detail.textContent = `Error code: ${code}`; message.append(detail); }
    const download = dialog.querySelector('[data-cm-download]');
    download.disabled = example || running;
    download.textContent = j.have?.cars ? 'Check and reinstall model pack' : 'Download and install models';
    dialog.querySelector('[data-cm-import]').disabled = example || running;
    dialog.querySelector('[data-cm-cancel]').hidden = example || !running;
  }
  async function poll() {
    clearTimeout(timer);
    const wasRunning = current?.state === 'running';
    try { current = await request(); failure = ''; }
    catch (error) { failure = error.message; }
    paint();
    if (wasRunning && current?.state === 'done') globalThis.dispatchEvent(new CustomEvent('sg-car-models-installed'));
    if (current?.state === 'running') timer = setTimeout(poll, 700);
  }
  async function act(action) {
    failure = '';
    try { current = await request(action); }
    catch (error) { failure = error.message; }
    paint();
    if (current?.state === 'running') { clearTimeout(timer); timer = setTimeout(poll, 500); }
  }
  async function open() {
    makeDialog();
    if (!dialog.open) dialog.showModal();
    paint();
    if (!example) await poll();
  }
  globalThis.SG_CAR_MODELS = {open};
  if (example) return;
  const mast = document.querySelector('.mast-side');
  if (mast) {
    const button = document.createElement('button'); button.type = 'button'; button.className = 'mast-pill';
    button.dataset.cmOpen = ''; button.textContent = '3D models'; button.addEventListener('click', open); mast.prepend(button);
  }
  // Offer setup once per browser, without requiring a save, sign-in or console connection.
  request().then(j => {
    current = j; paint();
    if (j.state === 'running') timer = setTimeout(poll, 700);
    let offered = false; try { offered = localStorage.getItem('sg-car-models-offered') === '1'; } catch { offered = true; }
    if (!j.have?.cars && !offered) {
      try { localStorage.setItem('sg-car-models-offered', '1'); } catch { /* setup remains available in the header */ }
      open();
    }
  }).catch(() => { /* the 3D models button remains available to retry */ });
})();
