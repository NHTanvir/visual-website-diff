#!/usr/bin/env python3
"""Serve any website with the review overlay injected — no change to the site's code.

Usage:
  review_proxy.py --target http://localhost:3000 --review-dir ./review --port 8790
  (add --insecure for a local HTTPS site with its own certificate)

- Proxies every request to --target.
- Adds <script src="/__review/mark.js"> before </body> in HTML responses.
- Serves /__review/* (mark.js and pages/*.json) from --review-dir.
- Rewrites absolute links to the target's origin so navigation stays on the proxy
  (WordPress and other CMSs print absolute URLs).

Listens on 127.0.0.1 only; share it with `ngrok http <port>`. Standard library only; HTML is buffered, other
responses are passed through. WebSocket upgrades (dev-server hot reload) are not proxied.
"""
import argparse, gzip, http.server, mimetypes, os, socketserver, ssl, urllib.error, urllib.parse, urllib.request, zlib

HOP = {'connection', 'keep-alive', 'proxy-authenticate', 'proxy-authorization', 'te', 'trailers', 'transfer-encoding', 'upgrade', 'content-length', 'content-encoding'}
TAG = b'<script src="/__review/mark.js" defer></script>'


def make_handler(target, review_dir, insecure=False):
    origin = urllib.parse.urlsplit(target)
    target_origin = f'{origin.scheme}://{origin.netloc}'
    handlers = [NoRedirect]
    if insecure:
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        handlers.append(urllib.request.HTTPSHandler(context=ctx))
    opener = urllib.request.build_opener(*handlers)

    class Handler(http.server.BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'

        def log_message(self, *args):
            pass

        def _review_file(self):
            rel = urllib.parse.unquote(urllib.parse.urlsplit(self.path).path[len('/__review/'):])
            full = os.path.realpath(os.path.join(review_dir, rel))
            if not full.startswith(os.path.realpath(review_dir) + os.sep) or not os.path.isfile(full):
                self.send_error(404)
                return
            with open(full, 'rb') as f:
                body = f.read()
            self.send_response(200)
            ctype = mimetypes.guess_type(full)[0] or 'application/octet-stream'
            self.send_header('Content-Type', ctype + '; charset=utf-8' if ctype.startswith('text/') or ctype.endswith(('json', 'javascript')) else ctype)
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _proxy(self):
            if self.path.startswith('/__review/'):
                return self._review_file()
            length = int(self.headers.get('Content-Length') or 0)
            data = self.rfile.read(length) if length else None
            headers = {k: v for k, v in self.headers.items() if k.lower() not in HOP and k.lower() != 'host'}
            headers['Accept-Encoding'] = 'identity'
            headers['Host'] = origin.netloc
            req = urllib.request.Request(target_origin + self.path, data=data, headers=headers, method=self.command)
            try:
                resp = opener.open(req, timeout=180)
            except urllib.error.HTTPError as e:
                resp = e
            except urllib.error.URLError as e:
                self.send_error(502, f'Cannot reach {target_origin}: {e.reason}')
                return
            body = resp.read()
            enc = (resp.headers.get('Content-Encoding') or '').lower()
            if enc == 'gzip':
                body = gzip.decompress(body)
            elif enc == 'deflate':
                body = zlib.decompress(body)
            ctype = resp.headers.get('Content-Type') or ''
            if 'text/html' in ctype:
                body = body.replace(target_origin.encode(), b'').replace(target_origin.replace('/', '\\/').encode(), b'')
                low = body.lower()
                i = low.rfind(b'</body>')
                body = body[:i] + TAG + body[i:] if i != -1 else body + TAG
            self.send_response(resp.status)
            for k, v in resp.headers.items():
                if k.lower() in HOP:
                    continue
                if k.lower() == 'location' and v.startswith(target_origin):
                    v = v[len(target_origin):] or '/'
                self.send_header(k, v)
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            if self.command != 'HEAD':
                self.wfile.write(body)

        do_GET = do_POST = do_HEAD = do_PUT = do_PATCH = do_DELETE = do_OPTIONS = _proxy

    return Handler


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--target', required=True, help='the NEW site, e.g. http://localhost:3000')
    ap.add_argument('--review-dir', required=True, help='folder holding mark.js and pages/*.json')
    ap.add_argument('--port', type=int, default=8790)
    ap.add_argument('--host', default='127.0.0.1', help='interface to listen on (0.0.0.0 lets other machines in)')
    ap.add_argument('--insecure', action='store_true', help='skip HTTPS certificate checks (local dev sites)')
    a = ap.parse_args()
    print(f'Review proxy on http://localhost:{a.port} -> {a.target}')
    Server((a.host, a.port), make_handler(a.target.rstrip('/'), os.path.abspath(a.review_dir), a.insecure)).serve_forever()


if __name__ == '__main__':
    main()
