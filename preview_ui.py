"""Serve the UI and a local FAQ API: python3 preview_ui.py.

Uses project FAQ data, not trained models. Explicit sample UI: /?demo=1.
"""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
import argparse
import json
from src.faq_service import FAQService


class PreviewServer(ThreadingHTTPServer):
    # Allow simultaneous desktop/phone asset requests and health polls.
    request_queue_size = 128
    daemon_threads = True


class PreviewHandler(SimpleHTTPRequestHandler):
    service = None

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(Path(__file__).parent / 'static'), **kwargs)

    def log_request(self, code='-', size='-'):
        # Avoid filling background-process output with routine polling/assets.
        if str(code).startswith(('4', '5')):
            super().log_request(code, size)

    def json_response(self, status, payload):
        body = json.dumps(payload).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if urlsplit(self.path).path == '/health':
            return self.json_response(200, {'status': 'ok', 'mode': 'local_faq'})
        return super().do_GET()

    def do_POST(self):
        if urlsplit(self.path).path != '/chat':
            return self.json_response(404, {'error': 'Unknown endpoint'})
        if self.headers.get_content_type() != 'application/json':
            return self.json_response(415, {'error': 'Send application/json'})
        try:
            size = int(self.headers.get('Content-Length', '0'))
        except ValueError:
            return self.json_response(400, {'error': 'Invalid content length'})
        if not 0 < size <= 16384:
            return self.json_response(413, {'error': 'Request body must be between 1 and 16384 bytes'})
        try:
            data = json.loads(self.rfile.read(size))
        except (ValueError, UnicodeError):
            return self.json_response(400, {'error': 'Invalid JSON'})
        message = data.get('message') if isinstance(data, dict) else None
        if not isinstance(message, str) or not message.strip() or len(message) > 2000:
            return self.json_response(400, {'error': 'message must contain 1–2000 characters'})
        return self.json_response(200, self.service.answer(message.strip()))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=8010)
    parser.add_argument('--host', default='127.0.0.1')
    args = parser.parse_args()
    PreviewHandler.service = FAQService()
    print(f'Local FAQ chatbot: http://{args.host}:{args.port}/', flush=True)
    PreviewServer((args.host, args.port), PreviewHandler).serve_forever()
