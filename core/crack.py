import os
import re


class Cracker:
    def __init__(self, pm, socketio):
        self.pm = pm
        self.socketio = socketio
        self.result = None

    def start(self, capfile, wordlist):
        self.result = None

        if not os.path.isabs(capfile) and not capfile.startswith('captures/'):
            capfile = os.path.join('captures', capfile)
        if not os.path.isabs(wordlist) and not wordlist.startswith('/'):
            wordlist = os.path.join('wordlists', wordlist)

        if not os.path.exists(capfile):
            return {'success': False, 'error': f'Cap file not found: {capfile}'}
        if not os.path.exists(wordlist):
            return {'success': False, 'error': f'Wordlist not found: {wordlist}'}

        cmd = ['aircrack-ng', '-w', wordlist, capfile]

        def check(line):
            if 'KEY FOUND' in line:
                m = re.search(r'KEY FOUND.*\[\s*(.+?)\s*\]', line)
                password = m.group(1) if m else 'unknown'
                self.result = password
                self.socketio.emit('crack_result', {'found': True, 'password': password})
            elif 'KEY NOT FOUND' in line or 'passphrase not in dictionary' in line.lower():
                self.socketio.emit('crack_result', {'found': False, 'message': 'Not in wordlist'})

        self.pm.run('cracker', cmd, on_line=check)
        return {'success': True}

    def stop(self):
        self.pm.stop('cracker')
        return {'success': True}
