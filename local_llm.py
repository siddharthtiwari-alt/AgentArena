"""Optional CPU-only llama.cpp adapter for a local Qwen3 GGUF."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import socket
import subprocess
from time import monotonic,sleep
from urllib.request import build_opener,ProxyHandler,Request
from urllib.error import URLError

ROOT = Path(__file__).resolve().parent


def runtime():
    if 'ARENA_RUNTIME' in os.environ:
        return Path(os.environ['ARENA_RUNTIME'])
    if (ROOT/'runtime').is_dir():
        return ROOT/'runtime'
    return ROOT.parent.parent/'work'/'remindra-runtime'


def installed():
    return all((runtime()/name).is_file() for name in ('model.gguf','bin/llama-server.exe'))


def request_data(obs):
    # Position and history come from the environment. No optimal route or score is sent.
    letters = {'RIGHT':'R','LEFT':'L','UP':'U','DOWN':'D'}
    choices = {letters[k]:k for k in obs.options}
    prompt = ('<|im_start|>system\nYou are a delivery robot. Find a short path to G. '
              'Avoid revisiting cells when possible. Choose one legal direction. '
              'R right, L left, U up, D down. x increases right, y increases down. '
              'Coordinates start at (0,0). # blocks movement. S is the original start.'
              '<|im_end|>\n<|im_start|>user\n'+'\n'.join(obs.board)+
              f'\nCurrent: {obs.position}. Goal: {obs.goal}. Recent path: {obs.history[-6:]}\n'+
              '\n'.join(f'{letter} moves to {obs.options[action]}' for letter,action in choices.items())+
              '\nPick one letter.<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n')
    grammar = 'root ::= '+' | '.join(json.dumps(k) for k in choices)
    return dict(prompt=prompt,temperature=0,n_predict=3,grammar=grammar,seed=42),choices


@contextmanager
def model():
    if not installed():
        raise RuntimeError('Missing local runtime. See README.md or run with --classic.')
    with socket.socket() as reserve:
        reserve.bind(('127.0.0.1',0))
        port = reserve.getsockname()[1]
    url = f'http://127.0.0.1:{port}'
    http = build_opener(ProxyHandler({}))
    args = [str(runtime()/'bin/llama-server.exe'),'-m',str(runtime()/'model.gguf'),
            '--host','127.0.0.1','--port',str(port),'-t','4','-ngl','0','-c','2048','-np','1']
    with (ROOT/'model.log').open('w') as log:
        proc = subprocess.Popen(args,stdout=log,stderr=log,creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            deadline = monotonic()+90
            while monotonic()<deadline and proc.poll() is None:
                try:
                    with http.open(url+'/health',timeout=2) as response:
                        if response.status==200:
                            break
                except (URLError,TimeoutError):
                    sleep(.2)
            else:
                raise RuntimeError('Model did not start. See model.log.')

            def choose(obs, builder=request_data):
                data,choices = builder(obs)
                req = Request(url+'/completion',json.dumps(data).encode(),{'Content-Type':'application/json'})
                with http.open(req,timeout=60) as response:
                    return choices.get(json.load(response)['content'].strip())
            yield choose
        finally:
            if proc.poll() is None:
                proc.terminate()
                proc.wait(timeout=10)
