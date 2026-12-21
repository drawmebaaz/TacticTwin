"""Windows-friendly entrypoint: starts a local-only web app on a free port."""
from __future__ import annotations
import socket
import threading
import webbrowser

import uvicorn


def choose_port():
    for port in range(8501, 8511):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            try:
                sock.bind(('127.0.0.1', port))
                return port
            except OSError:
                pass
    raise RuntimeError('Ports 8501–8510 are all occupied. Close other local dashboards and retry.')


def main():
    port = choose_port()
    address = f'http://127.0.0.1:{port}'
    print(f'\nTacticTwin 2.0  |  Match Studio\nOpen: {address}\nPress Ctrl+C to stop the local website.\n', flush=True)
    timer = threading.Timer(1.5, lambda: webbrowser.open(address))
    timer.daemon = True
    timer.start()
    uvicorn.run('webapp.server:app', host='127.0.0.1', port=port, workers=1, log_level='warning')


if __name__ == '__main__':
    main()
