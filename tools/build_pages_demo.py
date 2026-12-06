#!/usr/bin/env python3
"""Rebuild docs/demo/, the live demo on GitHub Pages, from examples/demo-site and the skill's scripts.

Run it after changing the demo site, pagediff.py or mark.js:  python3 tools/build_pages_demo.py
"""
import functools
import http.server
import os
import re
import shutil
import subprocess
import sys
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, 'examples', 'demo-site')
SCRIPTS = os.path.join(ROOT, 'skills', 'visual-website-diff', 'scripts')
OUT = os.path.join(ROOT, 'docs', 'demo')
BASE = '/visual-website-diff/demo/'
NOTE = ('<div style="background:#e6ecfb;color:#1b2540;font:500 14px/1.45 system-ui,sans-serif;'
        'padding:9px 16px;text-align:center">Live demo of <a href="/visual-website-diff/" '
        'style="color:#1b2540;font-weight:700">Visual Website Diff</a>. Yellow marks what changed '
        'since the old version of this site; the black boxes show the old text. '
        'Use ‹ Prev / Next › at the bottom right.</div>')
HEAD = '<meta name="robots" content="noindex">'
TAG = f'<script src="{BASE}__review/mark.js" data-root="{BASE}" defer></script>'


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def serve(directory):
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=directory))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f'http://127.0.0.1:{server.server_address[1]}'


def main():
    servers = [serve(os.path.join(SITE, 'old')), serve(os.path.join(SITE, 'new'))]
    (_, old), (_, new) = servers
    subprocess.run([sys.executable, os.path.join(SCRIPTS, 'pagediff.py'), '--new', new, '--old', old,
                    '--out', os.path.join(OUT, '__review', 'pages')], check=True)
    for server, _ in servers:
        server.shutdown()
        server.server_close()
    shutil.copy(os.path.join(SCRIPTS, 'mark.js'), os.path.join(OUT, '__review', 'mark.js'))
    src_root = os.path.join(SITE, 'new')
    for folder, _, files in os.walk(src_root):
        for name in files:
            if not name.endswith('.html'):
                continue
            with open(os.path.join(folder, name), encoding='utf-8') as f:
                html = f.read()
            html = html.replace('</head>', HEAD + '</head>', 1)
            html = re.sub(r'(<body[^>]*>)', lambda m: m.group(1) + NOTE, html, count=1)
            html = html.replace('</body>', TAG + '</body>', 1)
            dest = os.path.join(OUT, os.path.relpath(os.path.join(folder, name), src_root))
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with open(dest, 'w', encoding='utf-8') as f:
                f.write(html)
    print('docs/demo/ rebuilt')


if __name__ == '__main__':
    main()
