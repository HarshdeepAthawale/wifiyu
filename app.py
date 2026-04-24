#!/usr/bin/env python3
import os
import sys
import glob
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory
from flask_socketio import SocketIO

if os.geteuid() != 0:
    print("\n[!] Root privileges required. Run: sudo python3 app.py\n")
    sys.exit(1)

app = Flask(__name__, static_folder='static')
app.config['SECRET_KEY'] = 'wificracker-secret-2024'
socketio = SocketIO(app, cors_allowed_origins='*', async_mode='threading')

from core.process_manager import ProcessManager
from core.adapter import list_adapters, enable_monitor, disable_monitor
from core.scanner import Scanner
from core.capture import Capture
from core.crack import Cracker

pm = ProcessManager(socketio)
scanner = Scanner(pm, socketio)
capture = Capture(pm, socketio)
cracker = Cracker(pm, socketio)

Path('captures').mkdir(exist_ok=True)
Path('wordlists').mkdir(exist_ok=True)


# ── Static ────────────────────────────────────────────────────────────────────

@app.route('/')
def index():
    return send_from_directory('static', 'index.html')

@app.route('/static/<path:path>')
def static_files(path):
    return send_from_directory('static', path)


# ── Adapters ──────────────────────────────────────────────────────────────────

@app.route('/api/adapters')
def get_adapters():
    return jsonify(list_adapters())

@app.route('/api/monitor/start', methods=['POST'])
def start_monitor():
    iface = request.json.get('interface')
    if not iface:
        return jsonify({'success': False, 'error': 'interface required'}), 400
    return jsonify(enable_monitor(iface))

@app.route('/api/monitor/stop', methods=['POST'])
def stop_monitor():
    iface = request.json.get('interface')
    if not iface:
        return jsonify({'success': False, 'error': 'interface required'}), 400
    return jsonify(disable_monitor(iface))


# ── Scanner ───────────────────────────────────────────────────────────────────

@app.route('/api/scan/start', methods=['POST'])
def start_scan():
    iface = request.json.get('interface')
    if not iface:
        return jsonify({'success': False, 'error': 'interface required'}), 400
    return jsonify(scanner.start(iface))

@app.route('/api/scan/stop', methods=['POST'])
def stop_scan():
    return jsonify(scanner.stop())

@app.route('/api/scan/networks')
def get_networks():
    return jsonify(scanner.get_networks())


# ── Capture ───────────────────────────────────────────────────────────────────

@app.route('/api/capture/start', methods=['POST'])
def start_capture():
    data = request.json or {}
    required = ['interface', 'bssid', 'channel']
    missing = [k for k in required if not data.get(k)]
    if missing:
        return jsonify({'success': False, 'error': f'Missing: {missing}'}), 400
    return jsonify(capture.start(
        data['interface'], data['bssid'], data['channel'], data.get('essid', '')
    ))

@app.route('/api/capture/deauth', methods=['POST'])
def deauth():
    data = request.json or {}
    return jsonify(capture.deauth(
        data['interface'], data['bssid'], data.get('client', 'FF:FF:FF:FF:FF:FF')
    ))

@app.route('/api/capture/stop', methods=['POST'])
def stop_capture():
    return jsonify(capture.stop())

@app.route('/api/captures')
def list_captures():
    caps = sorted(glob.glob('captures/*.cap'))
    return jsonify([os.path.basename(c) for c in caps])


# ── Crack ─────────────────────────────────────────────────────────────────────

@app.route('/api/crack/start', methods=['POST'])
def start_crack():
    data = request.json or {}
    capfile = data.get('capfile', '')
    wordlist = data.get('wordlist', '')
    if not capfile or not wordlist:
        return jsonify({'success': False, 'error': 'capfile and wordlist required'}), 400
    return jsonify(cracker.start(capfile, wordlist))

@app.route('/api/crack/stop', methods=['POST'])
def stop_crack():
    return jsonify(cracker.stop())

@app.route('/api/wordlists')
def list_wordlists():
    local = [os.path.basename(f) for f in glob.glob('wordlists/*') if os.path.isfile(f)]
    system = [
        '/usr/share/wordlists/rockyou.txt',
        '/usr/share/wordlists/rockyou.txt.gz',
        '/usr/share/john/password.lst',
        '/usr/share/dict/words',
    ]
    system = [p for p in system if os.path.exists(p)]
    return jsonify({'local': local, 'system': system})


# ── SocketIO ──────────────────────────────────────────────────────────────────

@socketio.on('connect')
def on_connect():
    print(f"[+] Client connected")

@socketio.on('disconnect')
def on_disconnect():
    print(f"[-] Client disconnected")


# ── Main ──────────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    print("=" * 50)
    print("  WiFi Cracker — Web UI")
    print("  http://localhost:8080")
    print("=" * 50)
    socketio.run(app, host='0.0.0.0', port=8080, debug=False)
