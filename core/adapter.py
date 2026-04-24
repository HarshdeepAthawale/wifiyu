import subprocess
import re


def list_adapters():
    adapters = []
    try:
        result = subprocess.run(['iw', 'dev'], capture_output=True, text=True, timeout=5)
        current = None
        for line in result.stdout.splitlines():
            line = line.strip()
            m = re.match(r'Interface\s+(\S+)', line)
            if m:
                current = {'name': m.group(1), 'type': 'managed', 'addr': ''}
                adapters.append(current)
                continue
            if current:
                m = re.match(r'type\s+(\S+)', line)
                if m:
                    current['type'] = m.group(1)
                m = re.match(r'addr\s+(\S+)', line)
                if m:
                    current['addr'] = m.group(1)
    except Exception as e:
        return [{'error': str(e)}]
    return adapters


def enable_monitor(iface):
    try:
        subprocess.run(['airmon-ng', 'check', 'kill'], capture_output=True, timeout=10)
        result = subprocess.run(
            ['airmon-ng', 'start', iface],
            capture_output=True, text=True, timeout=20
        )
        output = result.stdout + result.stderr

        mon_iface = iface + 'mon'
        for pattern in [
            r'monitor mode vif enabled[^(]*\(([^)]+)\)',
            r'\(([a-z0-9]+mon[a-z0-9]*)\)',
            r'monitor mode enabled on\s+(\S+)',
        ]:
            m = re.search(pattern, output, re.IGNORECASE)
            if m:
                mon_iface = m.group(1).strip()
                break

        return {'success': True, 'monitor_interface': mon_iface, 'output': output}
    except Exception as e:
        return {'success': False, 'error': str(e)}


def disable_monitor(iface):
    try:
        result = subprocess.run(
            ['airmon-ng', 'stop', iface],
            capture_output=True, text=True, timeout=20
        )
        subprocess.run(['systemctl', 'start', 'NetworkManager'], capture_output=True, timeout=10)
        return {'success': True, 'output': result.stdout + result.stderr}
    except Exception as e:
        return {'success': False, 'error': str(e)}
