import os
import re
import time
import tempfile
import threading


class Scanner:
    def __init__(self, pm, socketio):
        self.pm = pm
        self.socketio = socketio
        self.networks = {}
        self.clients = {}
        self.scanning = False
        self.tmpdir = None

    def start(self, iface):
        self.networks = {}
        self.clients = {}
        self.scanning = True
        self.tmpdir = tempfile.mkdtemp()
        prefix = os.path.join(self.tmpdir, 'scan')

        cmd = ['airodump-ng', '--write', prefix, '--output-format', 'csv', '--write-interval', '2', iface]
        self.pm.run('scanner', cmd, cwd=self.tmpdir)

        threading.Thread(target=self._poll, args=(prefix + '-01.csv',), daemon=True).start()
        return {'success': True}

    def stop(self):
        self.scanning = False
        self.pm.stop('scanner')
        return {'success': True}

    def get_networks(self):
        return {'networks': list(self.networks.values()), 'clients': list(self.clients.values())}

    def _poll(self, csv_path):
        while self.scanning:
            try:
                if os.path.exists(csv_path):
                    self._parse(csv_path)
            except Exception:
                pass
            time.sleep(2)

    def _parse(self, csv_path):
        with open(csv_path, 'r', errors='replace') as f:
            content = f.read()

        # airodump CSV has two sections separated by blank line
        sections = re.split(r'\r?\n\r?\n', content, maxsplit=1)

        ap_section = sections[0]
        ap_lines = ap_section.strip().splitlines()
        for line in ap_lines[2:]:
            parts = [p.strip() for p in line.split(',')]
            if len(parts) < 14:
                continue
            bssid = parts[0].strip()
            if not re.match(r'([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}', bssid):
                continue
            self.networks[bssid] = {
                'bssid': bssid,
                'channel': parts[3].strip(),
                'speed': parts[4].strip(),
                'privacy': parts[5].strip(),
                'cipher': parts[6].strip(),
                'auth': parts[7].strip(),
                'power': parts[8].strip(),
                'beacons': parts[9].strip(),
                'essid': parts[13].strip() if len(parts) > 13 else '',
            }

        if len(sections) >= 2:
            client_lines = sections[1].strip().splitlines()
            for line in client_lines[2:]:
                parts = [p.strip() for p in line.split(',')]
                if len(parts) < 6:
                    continue
                mac = parts[0].strip()
                if not re.match(r'([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}', mac):
                    continue
                self.clients[mac] = {
                    'mac': mac,
                    'power': parts[3].strip(),
                    'packets': parts[4].strip(),
                    'bssid': parts[5].strip(),
                    'probed': parts[6].strip() if len(parts) > 6 else '',
                }

        self.socketio.emit('scan_update', {
            'networks': list(self.networks.values()),
            'clients': list(self.clients.values())
        })
