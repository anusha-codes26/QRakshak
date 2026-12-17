(() => {
  const $ = (id) => document.getElementById(id);
  const fileInput = $('qrFile');
  const dropZone = $('dropZone');
  const selectedFile = $('selectedFile');
  const analyzeButton = $('analyzeButton');
  let currentFile = null;
  let previewUrl = null;

  function reveal(id) { $(id).classList.remove('hidden'); }
  function conceal(id) { $(id).classList.add('hidden'); }
  function showMessage(message, kind = 'yellow') {
    $('resultPlaceholder').classList.add('hidden');
    $('loadingState').classList.add('hidden');
    const host = $('analysisResult');
    host.className = `analysis-result level-${kind}`;
    host.replaceChildren();
    const card = document.createElement('div');
    card.className = 'result-advice';
    card.textContent = message;
    host.append(card);
    host.classList.remove('hidden');
  }
  function setFile(file) {
    if (!file) return;
    const validType = ['image/png', 'image/jpeg'].includes(file.type) || /\.(png|jpe?g)$/i.test(file.name);
    if (!validType) { resetFile(); showMessage('Choose a PNG, JPG, or JPEG image.', 'yellow'); return; }
    if (file.size > 5 * 1024 * 1024) { resetFile(); showMessage('That image is larger than the 5 MB limit.', 'yellow'); return; }
    currentFile = file;
    $('fileName').textContent = file.name;
    $('fileSize').textContent = `${(file.size / 1024).toFixed(0)} KB · ready to inspect`;
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    previewUrl = URL.createObjectURL(file);
    $('previewThumb').replaceChildren();
    const image = document.createElement('img');
    image.alt = 'Preview of selected QR image';
    image.src = previewUrl;
    $('previewThumb').append(image);
    conceal('dropZone'); reveal('selectedFile');
    analyzeButton.disabled = false;
    $('resultPlaceholder').classList.remove('hidden');
    $('analysisResult').classList.add('hidden');
    $('loadingState').classList.add('hidden');
  }
  function resetFile() {
    currentFile = null;
    fileInput.value = '';
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    previewUrl = null;
    reveal('dropZone'); conceal('selectedFile');
    analyzeButton.disabled = true;
    $('resultPlaceholder').classList.remove('hidden');
    $('analysisResult').classList.add('hidden');
    $('loadingState').classList.add('hidden');
  }
  function addText(parent, tag, className, text) {
    const el = document.createElement(tag);
    if (className) el.className = className;
    el.textContent = text;
    parent.append(el);
    return el;
  }
  function renderResult(data) {
    const assessment = data.assessment;
    const host = $('analysisResult');
    host.className = `analysis-result level-${assessment.level}`;
    host.replaceChildren();

    const heading = document.createElement('div');
    heading.className = 'result-heading';
    addText(heading, 'span', 'result-indicator', assessment.level === 'green' ? '✓' : assessment.level === 'red' ? '!' : '◷');
    const titleGroup = document.createElement('div');
    addText(titleGroup, 'h3', '', assessment.title);
    addText(titleGroup, 'p', '', assessment.summary);
    heading.append(titleGroup);
    addText(heading, 'span', 'level-label', assessment.level.toUpperCase());
    host.append(heading);

    addText(host, 'div', 'result-section-title', data.payment.kind === 'upi_payment' ? 'PAYMENT DETAILS DECODED' : 'DECODED CONTENT');
    if (data.payment.kind === 'upi_payment') {
      const fields = document.createElement('div');
      fields.className = 'payment-grid';
      for (const field of data.payment.fields) {
        const item = document.createElement('div');
        item.className = 'payment-field';
        addText(item, 'span', '', field.label);
        addText(item, 'strong', '', field.value || 'Not provided');
        fields.append(item);
      }
      host.append(fields);
      if (assessment.record_match) {
        const label = assessment.record_match.type === 'trusted' ? 'Fictional trusted sample match' : 'Fictional suspicious sample match';
        addText(host, 'div', 'result-section-title', label.toUpperCase());
        addText(host, 'div', 'payment-field', `${assessment.record_match.name} · ${assessment.record_match.source}`);
      }
    } else {
      const raw = document.createElement('div');
      raw.className = 'payment-field';
      addText(raw, 'strong', '', data.decoded);
      host.append(raw);
    }

    addText(host, 'div', 'result-section-title', 'CHECKS PERFORMED');
    const checks = document.createElement('ul');
    checks.className = 'checks-list';
    const symbols = { pass: '✓', caution: '!', risk: '×', 'not-run': '–' };
    for (const check of assessment.checks) {
      const item = document.createElement('li');
      addText(item, 'span', `check-symbol check-${check.state}`, symbols[check.state] || '·');
      const detail = document.createElement('span');
      const label = document.createElement('strong');
      label.className = 'check-label';
      label.textContent = `${check.label}: `;
      detail.append(label, document.createTextNode(check.detail));
      item.append(detail); checks.append(item);
    }
    host.append(checks);
    addText(host, 'div', 'result-advice', assessment.guidance);
    const details = document.createElement('details');
    details.className = 'decoded-toggle';
    addText(details, 'summary', '', 'View full decoded text');
    addText(details, 'pre', '', data.decoded);
    host.append(details);
    const disclaimer = document.createElement('p');
    disclaimer.className = 'result-footnote';
    disclaimer.textContent = 'Prototype checks only. No bank, payment-network or real identity verification was performed.';
    host.append(disclaimer);
    const reset = document.createElement('button');
    reset.className = 'reset-scan'; reset.type = 'button'; reset.textContent = '↻ Check another QR'; reset.onclick = resetFile;
    host.append(reset);
    host.classList.remove('hidden');
    $('resultPlaceholder').classList.add('hidden');
  }
  async function analyze(file) {
    $('resultPlaceholder').classList.add('hidden');
    $('analysisResult').classList.add('hidden');
    reveal('loadingState'); analyzeButton.disabled = true;
    const form = new FormData();
    form.append('file', file, file.name || 'sample.png');
    try {
      const response = await fetch('/api/check', { method: 'POST', body: form });
      const data = await response.json();
      conceal('loadingState');
      if (!response.ok) showMessage(data.error || 'The QR could not be checked.', 'yellow');
      else renderResult(data);
    } catch (_error) {
      conceal('loadingState');
      showMessage('Could not reach the local QRakshak server. Start the Flask app and try again.', 'yellow');
    } finally {
      analyzeButton.disabled = !currentFile;
    }
  }

  dropZone.addEventListener('click', () => fileInput.click());
  fileInput.addEventListener('change', () => setFile(fileInput.files[0]));
  dropZone.addEventListener('dragover', (event) => { event.preventDefault(); dropZone.classList.add('dragover'); });
  dropZone.addEventListener('dragleave', () => dropZone.classList.remove('dragover'));
  dropZone.addEventListener('drop', (event) => { event.preventDefault(); dropZone.classList.remove('dragover'); setFile(event.dataTransfer.files[0]); });
  $('clearFile').addEventListener('click', resetFile);
  analyzeButton.addEventListener('click', () => currentFile && analyze(currentFile));

  document.querySelectorAll('[data-demo]').forEach((button) => button.addEventListener('click', async () => {
    const scenario = button.dataset.demo;
    button.disabled = true;
    try {
      const response = await fetch(`/api/demo/${encodeURIComponent(scenario)}.png`);
      if (!response.ok) throw new Error('Could not create the demo sample.');
      const blob = await response.blob();
      const file = new File([blob], `qraakshak-${scenario}.png`, { type: 'image/png' });
      setFile(file);
      await analyze(file);
    } catch (_error) {
      showMessage('Could not load that sample. Check that the local server is running.', 'yellow');
    } finally {
      button.disabled = false;
    }
  }));

  $('reportForm').addEventListener('submit', async (event) => {
    event.preventDefault();
    const reportForm = event.currentTarget;
    const feedback = $('reportFeedback');
    feedback.className = 'report-feedback';
    feedback.textContent = 'Adding to the local demo queue…';
    const form = new FormData(event.currentTarget);
    try {
      const response = await fetch('/api/reports', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ upi_id: form.get('upi_id'), reason: form.get('reason') }),
      });
      const data = await response.json();
      feedback.textContent = response.ok ? `${data.message} Reference: ${data.reference}.` : data.error;
      if (!response.ok) feedback.classList.add('error');
      else reportForm.reset();
    } catch (_error) {
      feedback.textContent = 'Could not reach the local server.';
      feedback.classList.add('error');
    }
  });

  $('menuToggle').addEventListener('click', () => {
    const open = $('mainNav').classList.toggle('open');
    $('menuToggle').setAttribute('aria-expanded', String(open));
    $('menuToggle').setAttribute('aria-label', open ? 'Close navigation' : 'Open navigation');
  });
  $('mainNav').addEventListener('click', (event) => {
    if (event.target.closest('a')) { $('mainNav').classList.remove('open'); $('menuToggle').setAttribute('aria-expanded', 'false'); }
  });
})();
