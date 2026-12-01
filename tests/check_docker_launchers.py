"""Run actual Windows CMD launchers, or their Docker commands on Linux.

There is no fake docker executable: Windows tests talk to a real Linux Docker
Engine under WSL2. Only pause/browser opening are disabled for unattended CI.
"""
from pathlib import Path
import argparse
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
FIXTURE_CODE = r'''
import copy,json,socketserver,threading,time
lock=threading.RLock();records={};copies={1:{},2:{}};alive={1:True,2:True};version=0
class Server(socketserver.ThreadingTCPServer):
 allow_reuse_address=True
 daemon_threads=True
def handler(role):
 class Handler(socketserver.StreamRequestHandler):
  def handle(self):
   global version
   request=json.loads(self.rfile.readline(1048577));action=request['action'];key=request.get('key')
   with lock:
    if action=='CI_OFFLINE' and role==0:
     alive[request['replica']]=False;result={'status':'OK'}
    elif role and not alive[role]:result={'status':'ERROR','error':'fixture offline'}
    elif role==0 and action in ('PUT','DELETE'):
     version+=1;entry={'value':request.get('value') if action=='PUT' else None,'version':version,'deleted':action=='DELETE'};records[key]=entry
     for rid in (1,2):
      if alive[rid]:copies[rid]=copy.deepcopy(records)
     result={'status':'OK','version':version}
    elif action=='GET':
     store=records if role==0 else copies[role];entry=store.get(key,{'value':None,'version':0,'deleted':False})
     result={**entry,'status':'NOT_FOUND' if key not in store or entry['deleted'] else 'OK','applied_version':version}
    else:result={'status':'ERROR','error':'unsupported'}
   self.wfile.write(json.dumps(result).encode()+b'\n')
 return Handler
servers=[]
for role,port in enumerate((9000,9001,9002)):
 server=Server(('0.0.0.0',port),handler(role));servers.append(server)
 threading.Thread(target=server.serve_forever,daemon=True).start()
print('FIXTURE_READY',flush=True)
while True:time.sleep(1)
'''


def free_port():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        return sock.getsockname()[1]


def http(url, path, params=None):
    if params is not None:
        path += '?' + urllib.parse.urlencode(params)
    request = urllib.request.Request(url + path, method='GET' if params is None else 'POST')
    with urllib.request.urlopen(request, timeout=15) as response:
        return json.load(response)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--windows-bat', action='store_true')
    args = parser.parse_args()
    if args.windows_bat and os.name != 'nt':
        raise RuntimeError('--windows-bat requires genuine Windows CMD')
    env = dict(os.environ, TRACKC_NONINTERACTIVE='1', TRACKC_NO_BROWSER='1',
               WEB_PORT=str(free_port()), COMPOSE_PROJECT_NAME='trackc-ci-' + str(os.getpid()))
    fixture_name = env['COMPOSE_PROJECT_NAME'] + '-storage'
    with tempfile.TemporaryDirectory(prefix='Track C source with spaces ') as directory:
        checkout = Path(directory) / 'Project With Spaces'
        shutil.copytree(ROOT, checkout, ignore=shutil.ignore_patterns('.git', '__pycache__', '.venv', 'artifacts'))

        def command(argv, check=True, input=None):
            result = subprocess.run(argv, cwd=checkout, env=env, text=True, input=input,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding='utf-8', errors='replace', timeout=360)
            print(result.stdout, end='', flush=True)
            if check and result.returncode:
                raise RuntimeError(f'Command failed ({result.returncode}): {argv!r}')
            return result

        def launcher(filename):
            if args.windows_bat:
                # /s /c with an outer quote pair is required for paths containing spaces.
                executable = env.get('COMSPEC', 'cmd.exe')
                command_line = f'"{executable}" /d /s /c ""{checkout / filename}""'
                result = subprocess.run(command_line, cwd=Path(directory), env=env, text=True,
                                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding='utf-8', errors='replace', timeout=600)
                print(result.stdout, end='', flush=True)
                if result.returncode:
                    raise RuntimeError(f'{filename} failed in Windows CMD: {result.returncode}')
                assert 'Press any key' not in result.stdout
            else:
                lines = (checkout / filename).read_text().splitlines()
                line = next(line for line in lines if line.startswith('docker compose') and
                            (' up ' in line or ' down ' in line))
                import shlex
                command(shlex.split(line))

        try:
            launcher('run_mock.bat')
            url = 'http://127.0.0.1:' + env['WEB_PORT']
            assert http(url, '/api/state')['mode'] == 'demo'
            assert command(['docker', 'compose', 'port', 'proxy', '8090']).stdout.strip().endswith(':' + env['WEB_PORT'])
            for number in (1, 2, 3):
                result = http(url, f'/api/demo_test{number}', {})
                assert result['status'] == 'OK', result
                assert result['source'] == ('Replica 1' if number == 2 else 'Replica 2'), result
            print('PASS: mock BAT/command, browser port, three consistency/failover demos', flush=True)

            # Separate networked storage process outside the application container.
            network = env['COMPOSE_PROJECT_NAME'] + '_default'
            control_port = free_port()
            command(['docker', 'run', '-d', '--name', fixture_name, '--network', network,
                     '-p', f'127.0.0.1:{control_port}:9000',
                     '--entrypoint', 'python3', 'trackc-student3:local', '-u', '-c', FIXTURE_CODE])
            deadline = time.monotonic() + 60
            while time.monotonic() < deadline:
                logs = command(['docker', 'logs', fixture_name]).stdout
                if 'FIXTURE_READY' in logs:
                    break
                time.sleep(1)
            else:
                raise RuntimeError('External fixture did not start')
            for key, port in [('PRIMARY_ADDR', 9000), ('REPLICA1_ADDR', 9001), ('REPLICA2_ADDR', 9002)]:
                env[key] = f'{fixture_name}:{port}'
            launcher('run_real.bat')
            external_state = http(url, '/api/state')
            print('External endpoints: ' + json.dumps(external_state['addresses']), flush=True)
            assert external_state['mode'] == 'external'
            assert external_state['addresses']['r1'] == env['REPLICA1_ADDR'], external_state['addresses']
            assert external_state['addresses']['r2'] == env['REPLICA2_ADDR'], external_state['addresses']
            assert http(url, '/api/put', {'key': 'ci', 'val': 'Windows/Linux test'})['status'] == 'OK'
            first_read = http(url, '/api/get', {'key': 'ci'})
            print('External initial read: ' + json.dumps(first_read), flush=True)
            assert first_read['value'] == 'Windows/Linux test'
            assert first_read['source'] == 'Replica 1', first_read
            # Control the fixture over the same real TCP protocol from the host.
            # Acknowledgement proves the outage happened before testing failover.
            with socket.create_connection(('127.0.0.1', control_port), timeout=15) as control:
                control.sendall(json.dumps({'action': 'CI_OFFLINE', 'replica': 1}).encode() + b'\n')
                with control.makefile('rb') as stream:
                    acknowledgement = json.loads(stream.readline())
            print('Offline response: ' + json.dumps(acknowledgement), flush=True)
            assert acknowledgement['status'] == 'OK', acknowledgement
            after_failure = http(url, '/api/get', {'key': 'ci'})
            print('External read after outage: ' + json.dumps(after_failure), flush=True)
            assert after_failure['source'] == 'Replica 2', after_failure
            assert http(url, '/api/delete', {'key': 'ci'})['status'] == 'OK'
            assert http(url, '/api/get', {'key': 'ci'})['status'] == 'NOT_FOUND'
            print('PASS: real BAT/command, separate storage container, PUT/GET/DELETE and failover', flush=True)

            # The fixture is not an app service; detach it before Compose removes its network.
            command(['docker', 'rm', '-f', fixture_name])
            launcher('stop_docker.bat')
            assert not command(['docker', 'compose', 'ps', '-a', '-q']).stdout.strip()
            print('PASS: stop BAT/command, no application container left', flush=True)
        finally:
            command(['docker', 'rm', '-f', fixture_name], check=False)
            command(['docker', 'compose', 'down', '--timeout', '10'], check=False)
    print('PASS: actual Windows CMD + actual Linux Docker Engine' if args.windows_bat
          else 'PASS: Linux Docker integration', flush=True)


if __name__ == '__main__':
    main()
