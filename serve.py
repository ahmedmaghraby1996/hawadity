"""Tiny local server: serves this folder and lets the recorder page save clips into ./voice (localhost only)."""
import http.server, os, re, sys

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)

class H(http.server.SimpleHTTPRequestHandler):
    def do_PUT(self):
        m = re.fullmatch(r'/voice/([A-Za-z0-9_][A-Za-z0-9_.-]{0,59})', self.path)
        n = int(self.headers.get('Content-Length', 0))
        if not m or n > 8_000_000:
            self.send_error(400); return
        os.makedirs('voice', exist_ok=True)
        with open(os.path.join('voice', m.group(1)), 'wb') as f:
            f.write(self.rfile.read(n))
        self.send_response(204); self.end_headers()

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()

http.server.ThreadingHTTPServer(('127.0.0.1', PORT), H).serve_forever()
