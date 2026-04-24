import subprocess
import threading
import os
import signal


class ProcessManager:
    def __init__(self, socketio):
        self.socketio = socketio
        self.processes = {}

    def run(self, name, cmd, on_line=None, cwd=None):
        self.stop(name)

        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            cwd=cwd,
            env=os.environ.copy(),
            preexec_fn=os.setsid
        )
        self.processes[name] = process

        def stream():
            try:
                for line in process.stdout:
                    line = line.rstrip()
                    if line:
                        self.socketio.emit('output', {'process': name, 'line': line})
                        if on_line:
                            on_line(line)
            except Exception:
                pass
            finally:
                process.wait()
                self.socketio.emit('process_end', {
                    'process': name,
                    'returncode': process.returncode
                })
                if self.processes.get(name) is process:
                    self.processes.pop(name, None)

        threading.Thread(target=stream, daemon=True).start()
        return process

    def run_sync(self, cmd, timeout=15):
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
            return r.stdout + r.stderr
        except subprocess.TimeoutExpired:
            return ''
        except Exception as e:
            return str(e)

    def stop(self, name):
        proc = self.processes.pop(name, None)
        if proc and proc.poll() is None:
            try:
                os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
            except Exception:
                try:
                    proc.terminate()
                except Exception:
                    pass

    def is_running(self, name):
        proc = self.processes.get(name)
        return proc is not None and proc.poll() is None
