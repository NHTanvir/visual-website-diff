"""End-to-end tests: diff the demo site with pagediff.py, then serve it through review_proxy.py.

Run from the repository root: python3 -m unittest discover -s tests -v
"""
import functools
import http.server
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, 'skills', 'visual-website-diff', 'scripts')
SITE = os.path.join(ROOT, 'examples', 'demo-site')
TAG = '<script src="/__review/mark.js" defer></script>'


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def serve(directory):
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=directory))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f'http://127.0.0.1:{server.server_address[1]}'


def free_port():
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


def fetch(url):
    try:
        with urllib.request.urlopen(url, timeout=10) as r:
            return r.status, r.read().decode('utf-8')
    except urllib.error.HTTPError as e:
        with e:
            return e.code, e.read().decode('utf-8', 'replace')


def start_proxy(target, review_dir):
    port = free_port()
    proc = subprocess.Popen([sys.executable, os.path.join(SCRIPTS, 'review_proxy.py'), '--target', target,
                             '--review-dir', review_dir, '--port', str(port)], stdout=subprocess.DEVNULL)
    for _ in range(50):
        try:
            socket.create_connection(('127.0.0.1', port), timeout=0.2).close()
            return proc, f'http://127.0.0.1:{port}'
        except OSError:
            time.sleep(0.1)
    proc.kill()
    raise RuntimeError('review_proxy.py did not start')


class DemoSite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.servers = [serve(os.path.join(SITE, 'old')), serve(os.path.join(SITE, 'new'))]
        (_, cls.old), (_, cls.new) = cls.servers
        cls.tmp = tempfile.mkdtemp()
        cls.output = subprocess.run(
            [sys.executable, os.path.join(SCRIPTS, 'pagediff.py'), '--new', cls.new, '--old', cls.old,
             '--out', os.path.join(cls.tmp, 'pages')],
            capture_output=True, text=True, check=True).stdout
        shutil.copy(os.path.join(SCRIPTS, 'mark.js'), cls.tmp)
        cls.proxy, cls.url = start_proxy(cls.new, cls.tmp)

    @classmethod
    def tearDownClass(cls):
        cls.proxy.terminate()
        cls.proxy.wait()
        for server, _ in cls.servers:
            server.shutdown()
            server.server_close()
        shutil.rmtree(cls.tmp)

    def page(self, key):
        with open(os.path.join(self.tmp, 'pages', key + '.json'), encoding='utf-8') as f:
            return json.load(f)

    def entry(self, key, text):
        return next(e for e in self.page(key)['entries'] if e['text'] == text)

    def test_counts_the_changes_on_every_page_of_the_sitemap(self):
        self.assertEqual(self.output.splitlines(), ['3 /', '5 /menu/', '2 /visit/', 'NEW PAGE /catering/'])

    def test_keeps_the_old_text_of_a_changed_block(self):
        self.assertEqual(self.entry('menu', '$2.80')['old'], '$2.50')

    def test_marks_only_the_changed_words(self):
        e = self.entry('home', 'Monday to Saturday, 7am to 6pm. Closed on Sundays.')
        self.assertEqual([e['text'][a:b] for a, b in e['spans']], ['Saturday, 7am', '6pm.', 'Sundays.'])
        self.assertEqual([e['old'][a:b] for a, b in e['gone']], ['Friday, 8am', '5pm.', 'weekends.'])

    def test_records_removed_text_where_it_was(self):
        e = self.entry('visit', '12 Mill Street, next to the bakery. Free parking behind the café.')
        self.assertEqual(e['removed'], ['Card payments only.'])

    def test_a_menu_link_is_its_own_block(self):
        self.assertTrue(self.entry('home', 'Catering')['isNew'])

    def test_flags_a_page_the_old_site_does_not_have(self):
        self.assertTrue(self.page('catering')['newPage'])

    def test_proxy_injects_the_overlay_into_html(self):
        status, body = fetch(self.url + '/menu/')
        self.assertEqual(status, 200)
        self.assertIn('Oat milk is free.', body)
        self.assertEqual(body.count(TAG), 1)

    def test_proxy_serves_the_review_files(self):
        status, body = fetch(self.url + '/__review/pages/menu.json')
        self.assertEqual(status, 200)
        self.assertEqual(len(json.loads(body)['entries']), 5)

    def test_proxy_refuses_paths_outside_the_review_folder(self):
        status, _ = fetch(self.url + '/__review/%2e%2e/%2e%2e/%2e%2e/etc/passwd')
        self.assertEqual(status, 404)

    def test_proxy_reports_a_site_that_is_down(self):
        proc, url = start_proxy(f'http://127.0.0.1:{free_port()}', self.tmp)
        try:
            status, body = fetch(url + '/')
        finally:
            proc.terminate()
            proc.wait()
        self.assertEqual(status, 502)
        self.assertIn('Cannot reach', body)


if __name__ == '__main__':
    unittest.main()
