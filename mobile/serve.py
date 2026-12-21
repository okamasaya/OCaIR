"""Serve only the bundled studio to a phone on a trusted private LAN."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import secrets, socket, sys, ipaddress

root = Path(__file__).resolve().parent
html = (root / 'studio.html' if (root / 'studio.html').exists() else root.parent / 'prototype/studio.html').read_bytes()
route = '/' + secrets.token_urlsafe(16)

class Studio(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != route:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header('Content-Type','text/html; charset=utf-8')
        self.send_header('Content-Length',str(len(html)))
        self.send_header('Cache-Control','no-store')
        self.end_headers()
        self.wfile.write(html)
    def log_message(self,*args):
        pass

if __name__ == '__main__':
    if len(sys.argv)>1:
        host=sys.argv[1]
    else:
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock:
            sock.connect(('192.0.2.1',80))
            host=sock.getsockname()[0]
    if not ipaddress.IPv4Address(host).is_private or host=='0.0.0.0':
        sys.exit('指定したIPを確認してください')
    with ThreadingHTTPServer((host,0),Studio) as server:
        print(f'http://{host}:{server.server_port}{route}',flush=True)
        server.serve_forever()
