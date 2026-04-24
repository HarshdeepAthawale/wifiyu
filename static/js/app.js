/* global io */
const socket = io();

// ── State ──────────────────────────────────────────────────────────────────
const state = {
  adapters: [],
  monitorIface: null,
  networks: [],
  clients: [],
  selectedNetwork: null,
  scanning: false,
  capturing: false,
  cracking: false,
  handshakeFound: false,
  captureFile: null,
};

// ── Helpers ────────────────────────────────────────────────────────────────
async function api(path, method = 'GET', body = null) {
  const opts = { method, headers: { 'Content-Type': 'application/json' } };
  if (body) opts.body = JSON.stringify(body);
  const r = await fetch(path, opts);
  return r.json();
}

function toast(msg, type = 'info') {
  const el = document.createElement('div');
  el.className = `toast ${type}`;
  el.textContent = msg;
  document.getElementById('toast-container').appendChild(el);
  setTimeout(() => el.remove(), 4000);
}

function stripAnsi(str) {
  return str
    .replace(/[\x1B\x9B][[()#;?]*(?:[0-9]{1,4}(?:;[0-9]{0,4})*)?[0-9A-ORZcf-nqry=><~]/g, '')
    .replace(/[^\x20-\x7E]/g, '')
    .trim();
}

function termLog(line, cls = '') {
  const clean = stripAnsi(line);
  if (!clean) return;
  const out = document.getElementById('terminal-output');
  const d = document.createElement('div');
  d.className = `tline ${cls}`;
  d.textContent = clean;
  out.appendChild(d);
  out.scrollTop = out.scrollHeight;
}

function clearTerminal() {
  document.getElementById('terminal-output').innerHTML = '';
}

function signalBars(power) {
  const p = parseInt(power) || -100;
  const pct = Math.max(0, Math.min(100, 2 * (p + 100)));
  const lit = Math.round(pct / 25);
  const heights = ['4px', '7px', '10px', '13px'];
  return '<div class="signal-bar">' +
    heights.map((h, i) =>
      `<span style="height:${h}" class="${i < lit ? 'lit' : ''}"></span>`
    ).join('') + '</div>';
}

function encClass(privacy) {
  if (!privacy) return 'enc-open';
  if (privacy.includes('WPA3')) return 'enc-wpa3';
  if (privacy.includes('WPA2')) return 'enc-wpa2';
  if (privacy.includes('WPA')) return 'enc-wpa2';
  if (privacy.includes('WEP')) return 'enc-wep';
  return 'enc-open';
}

// ── Navigation ─────────────────────────────────────────────────────────────
document.querySelectorAll('.nav-item').forEach(item => {
  item.addEventListener('click', () => {
    const panel = item.dataset.panel;
    document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
    document.querySelectorAll('.panel').forEach(p => p.classList.remove('active'));
    item.classList.add('active');
    document.getElementById(panel).classList.add('active');

    if (panel === 'panel-adapters') loadAdapters();
    if (panel === 'panel-crack') loadCrackOptions();
  });
});

// ── Adapters panel ─────────────────────────────────────────────────────────
async function loadAdapters() {
  const list = document.getElementById('adapter-list');
  list.innerHTML = '<div class="empty-state">Loading...</div>';
  let adapters = await api('/api/adapters');
  if (!Array.isArray(adapters)) adapters = [];
  state.adapters = adapters;

  if (!adapters.length || adapters[0]?.error) {
    list.innerHTML = '<div class="empty-state">No wireless interfaces found — try unplugging and re-plugging your adapter, then click Refresh</div>';
    return;
  }

  list.innerHTML = adapters.map(a => `
    <div class="adapter-row">
      <div class="adapter-info">
        <div class="adapter-name">${a.name}</div>
        <div class="adapter-meta">${a.addr || 'N/A'}</div>
      </div>
      <div class="adapter-actions">
        <span class="badge ${a.type === 'monitor' ? 'badge-monitor' : 'badge-managed'}">${a.type}</span>
        ${a.type !== 'monitor'
          ? `<button class="btn btn-green" onclick="startMonitor('${a.name}')">Monitor Mode</button>`
          : `<button class="btn btn-red" onclick="stopMonitor('${a.name}')">Stop Monitor</button>`
        }
      </div>
    </div>
  `).join('');

  populateIfaceSelects();
}

async function startMonitor(iface) {
  toast(`Enabling monitor mode on ${iface}...`, 'info');
  const r = await api('/api/monitor/start', 'POST', { interface: iface });
  if (r.success) {
    state.monitorIface = r.monitor_interface;
    toast(`Monitor mode: ${r.monitor_interface}`, 'success');
    document.getElementById('status-monitor').textContent = r.monitor_interface;
    document.getElementById('status-monitor').closest('.pill').classList.add('active');
    termLog(`[+] Monitor mode enabled: ${r.monitor_interface}`);
    await loadAdapters();
    // Auto-select monitor interface in all dropdowns
    ['select-scan-iface', 'select-capture-iface', 'select-deauth-iface'].forEach(id => {
      const el = document.getElementById(id);
      if (el) {
        const opt = Array.from(el.options).find(o => o.value === r.monitor_interface);
        if (opt) el.value = r.monitor_interface;
      }
    });
  } else {
    toast(r.error || 'Failed', 'error');
    termLog(`[!] ${r.error}`, 'err');
  }
}

async function stopMonitor(iface) {
  const r = await api('/api/monitor/stop', 'POST', { interface: iface });
  if (r.success) {
    toast('Monitor mode disabled', 'success');
    state.monitorIface = null;
    document.getElementById('status-monitor').textContent = 'none';
    document.getElementById('status-monitor').closest('.pill').classList.remove('active');
    termLog(`[-] Monitor mode stopped`);
    loadAdapters();
  } else {
    toast(r.error || 'Failed', 'error');
  }
}

function populateIfaceSelects() {
  const ifaces = state.adapters.map(a => a.name);
  ['select-scan-iface', 'select-capture-iface', 'select-deauth-iface'].forEach(id => {
    const el = document.getElementById(id);
    if (!el) return;
    const current = el.value;
    el.innerHTML = ifaces.map(i => `<option value="${i}">${i}</option>`).join('');
    if (current && ifaces.includes(current)) el.value = current;
  });
}

// ── Scanner panel ─────────────────────────────────────────────────────────
document.getElementById('btn-start-scan').addEventListener('click', async () => {
  const iface = document.getElementById('select-scan-iface').value;
  if (!iface) { toast('Select an interface', 'error'); return; }
  clearTerminal();
  const r = await api('/api/scan/start', 'POST', { interface: iface });
  if (r.success) {
    state.scanning = true;
    document.getElementById('btn-start-scan').disabled = true;
    document.getElementById('btn-stop-scan').disabled = false;
    document.getElementById('status-scan').classList.add('scanning');
    document.getElementById('status-scan').textContent = 'Scanning';
    toast('Scan started', 'success');
  } else {
    toast(r.error || 'Failed to start scan', 'error');
  }
});

document.getElementById('btn-stop-scan').addEventListener('click', async () => {
  await api('/api/scan/stop', 'POST');
  state.scanning = false;
  document.getElementById('btn-start-scan').disabled = false;
  document.getElementById('btn-stop-scan').disabled = true;
  document.getElementById('status-scan').classList.remove('scanning');
  document.getElementById('status-scan').textContent = 'Idle';
  toast('Scan stopped', 'info');
});

function renderNetworkTable(networks) {
  const tbody = document.getElementById('network-tbody');
  if (!networks.length) {
    tbody.innerHTML = '<tr><td colspan="8"><div class="empty-state">No networks found yet...</div></td></tr>';
    return;
  }
  tbody.innerHTML = networks.map(n => `
    <tr data-bssid="${n.bssid}" onclick="selectNetwork(${JSON.stringify(n).replace(/"/g, '&quot;')})">
      <td>${n.essid || '<hidden>'}</td>
      <td style="font-family:monospace;font-size:11px">${n.bssid}</td>
      <td>${n.channel}</td>
      <td>${signalBars(n.power)} ${n.power}</td>
      <td class="${encClass(n.privacy)}">${n.privacy}</td>
      <td>${n.cipher || '-'}</td>
      <td>${n.auth || '-'}</td>
      <td><button class="btn btn-blue" style="padding:3px 10px;font-size:11px" onclick="event.stopPropagation();selectNetwork(${JSON.stringify(n).replace(/"/g, '&quot;')})">Target</button></td>
    </tr>
  `).join('');
}

function selectNetwork(network) {
  state.selectedNetwork = network;
  document.querySelectorAll('#network-tbody tr').forEach(r => {
    r.classList.toggle('selected', r.dataset.bssid === network.bssid);
  });
  toast(`Target set: ${network.essid || network.bssid}`, 'success');

  document.getElementById('target-essid').textContent = network.essid || '<hidden>';
  document.getElementById('target-bssid').textContent = network.bssid;
  document.getElementById('target-channel').textContent = `Ch ${network.channel} | ${network.privacy}`;
  document.getElementById('select-capture-iface').value = state.monitorIface || '';

  document.querySelector('[data-panel="panel-capture"]').click();
}

// ── Capture panel ─────────────────────────────────────────────────────────
document.getElementById('btn-start-capture').addEventListener('click', async () => {
  const n = state.selectedNetwork;
  if (!n) { toast('No target selected — go to Scanner first', 'error'); return; }
  const iface = document.getElementById('select-capture-iface').value;
  if (!iface) { toast('Select capture interface', 'error'); return; }

  clearTerminal();
  state.handshakeFound = false;
  setHandshakeStatus(false);

  const r = await api('/api/capture/start', 'POST', {
    interface: iface,
    bssid: n.bssid,
    channel: n.channel,
    essid: n.essid
  });

  if (r.success) {
    state.capturing = true;
    state.captureFile = r.capfile;
    document.getElementById('btn-start-capture').disabled = true;
    document.getElementById('btn-stop-capture').disabled = false;
    document.getElementById('btn-deauth').disabled = false;
    document.getElementById('status-cap').classList.add('capturing');
    document.getElementById('status-cap').textContent = 'Capturing';
    toast(`Capturing on ${n.essid || n.bssid}`, 'success');
    termLog(`[*] Capture started: ${r.capfile}`);
  } else {
    toast(r.error || 'Capture failed', 'error');
  }
});

document.getElementById('btn-deauth').addEventListener('click', async () => {
  const n = state.selectedNetwork;
  if (!n) { toast('No target selected', 'error'); return; }
  const iface = document.getElementById('select-deauth-iface').value;
  await api('/api/capture/deauth', 'POST', {
    interface: iface,
    bssid: n.bssid,
    client: 'FF:FF:FF:FF:FF:FF'
  });
  toast('Deauth packets sent (x10)', 'info');
  termLog('[*] Deauth attack launched — forcing client reconnect...');
});

document.getElementById('btn-stop-capture').addEventListener('click', async () => {
  const r = await api('/api/capture/stop', 'POST');
  state.capturing = false;
  document.getElementById('btn-start-capture').disabled = false;
  document.getElementById('btn-stop-capture').disabled = true;
  document.getElementById('btn-deauth').disabled = true;
  document.getElementById('status-cap').classList.remove('capturing');
  document.getElementById('status-cap').textContent = 'Idle';
  toast('Capture stopped', 'info');
  if (r.capfile) {
    termLog(`[+] Cap saved: ${r.capfile}`);
    state.captureFile = r.capfile;
  }
});

function setHandshakeStatus(found) {
  const el = document.getElementById('handshake-status');
  if (found) {
    el.className = 'handshake-status found';
    document.getElementById('handshake-text').textContent = '✓ Handshake captured!';
    toast('Handshake captured! Ready to crack.', 'success');
  } else {
    el.className = 'handshake-status waiting';
    document.getElementById('handshake-text').textContent = 'Waiting for handshake...';
  }
}

// ── Crack panel ───────────────────────────────────────────────────────────
async function loadCrackOptions() {
  const caps = await api('/api/captures');
  const wls = await api('/api/wordlists');

  const capSel = document.getElementById('select-capfile');
  capSel.innerHTML = caps.map(c => `<option value="${c}">${c}</option>`).join('');
  if (state.captureFile) {
    const base = state.captureFile.replace('captures/', '');
    capSel.value = base;
  }

  const wlSel = document.getElementById('select-wordlist');
  const allWl = [...wls.local.map(w => ({ label: w, val: w })),
                  ...wls.system.map(w => ({ label: w, val: w }))];
  wlSel.innerHTML = allWl.map(w => `<option value="${w.val}">${w.label}</option>`).join('');
}

document.getElementById('btn-start-crack').addEventListener('click', async () => {
  const capfile = document.getElementById('select-capfile').value;
  const wordlist = document.getElementById('select-wordlist').value ||
                   document.getElementById('input-wordlist').value;
  if (!capfile) { toast('Select a cap file', 'error'); return; }
  if (!wordlist) { toast('Select or enter a wordlist path', 'error'); return; }

  clearTerminal();
  document.getElementById('crack-result').className = 'result-box';
  state.cracking = true;
  document.getElementById('btn-start-crack').disabled = true;
  document.getElementById('btn-stop-crack').disabled = false;

  const r = await api('/api/crack/start', 'POST', { capfile, wordlist });
  if (r.success) {
    toast('Cracking started...', 'info');
    termLog(`[*] aircrack-ng started — wordlist: ${wordlist}`);
  } else {
    toast(r.error || 'Failed', 'error');
    termLog(`[!] ${r.error}`, 'err');
    state.cracking = false;
    document.getElementById('btn-start-crack').disabled = false;
    document.getElementById('btn-stop-crack').disabled = true;
  }
});

document.getElementById('btn-stop-crack').addEventListener('click', async () => {
  await api('/api/crack/stop', 'POST');
  state.cracking = false;
  document.getElementById('btn-start-crack').disabled = false;
  document.getElementById('btn-stop-crack').disabled = true;
  toast('Cracking stopped', 'info');
});

// ── SocketIO events ────────────────────────────────────────────────────────
socket.on('output', ({ process, line }) => {
  termLog(`[${process}] ${line}`);
});

socket.on('process_end', ({ process, returncode }) => {
  termLog(`[${process}] exited (code ${returncode})`, 'info');
  if (process === 'cracker') {
    state.cracking = false;
    document.getElementById('btn-start-crack').disabled = false;
    document.getElementById('btn-stop-crack').disabled = true;
  }
});

socket.on('scan_update', ({ networks, clients }) => {
  state.networks = networks;
  state.clients = clients;
  renderNetworkTable(networks);
  document.getElementById('scan-count').textContent = `${networks.length} networks`;
});

socket.on('handshake_captured', ({ bssid, capfile }) => {
  state.handshakeFound = true;
  state.captureFile = capfile;
  setHandshakeStatus(true);
  termLog(`[+] HANDSHAKE CAPTURED: ${bssid} → ${capfile}`, '');
});

socket.on('crack_result', ({ found, password, message }) => {
  state.cracking = false;
  document.getElementById('btn-start-crack').disabled = false;
  document.getElementById('btn-stop-crack').disabled = true;
  const box = document.getElementById('crack-result');
  if (found) {
    box.className = 'result-box found';
    document.getElementById('crack-password').textContent = password;
    toast(`Password found: ${password}`, 'success');
    termLog(`[+] KEY FOUND: ${password}`);
  } else {
    box.className = 'result-box notfound';
    document.getElementById('crack-password').textContent = message || 'Not found';
    toast('Password not in wordlist', 'error');
  }
});

socket.on('connect', () => termLog('[+] Connected to server', 'info'));
socket.on('disconnect', () => termLog('[!] Disconnected from server', 'err'));

// ── Init ───────────────────────────────────────────────────────────────────
document.getElementById('btn-stop-scan').disabled = true;
document.getElementById('btn-stop-capture').disabled = true;
document.getElementById('btn-deauth').disabled = true;
document.getElementById('btn-stop-crack').disabled = true;

loadAdapters();
