#!/usr/bin/env python3
"""Compare every page of a site between two running versions and write one
review JSON per page for mark.js.

Usage:
  pagediff.py --new http://localhost:3000 --old http://localhost:3001 \
              --out <site>/public/__review/pages [--paths paths.txt]

Pages come from <new>/sitemap.xml (or --sitemap, e.g. /wp-sitemap.xml; sitemap
indexes are followed) unless --paths lists them, one path per line.
A page the old site answers non-200 for is written as {"newPage": true}.
"""
import argparse, difflib, json, os, re, ssl, sys, urllib.error, urllib.request
from html.parser import HTMLParser

# Must stay identical to BLOCK/SKIP in mark.js: both sides split text into the same runs.
BLOCK = set('p li h1 h2 h3 h4 h5 h6 td th dt dd div section article header footer nav main aside ul ol dl table tr thead tbody tfoot figure figcaption blockquote label button form details summary pre'.split())
SKIP = set('script style noscript template svg head title'.split())
# A link inside these is its own item: menus are rows of links with no space between them.
NAV = {'nav', 'header', 'footer'}
VOID = set('img br input meta link hr source wbr area col embed param track base'.split())


class Runs(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack, self.runs, self.cur, self.skip, self.body, self.imgs = [], [], None, 0, False, []

    def handle_starttag(self, tag, attrs):
        if tag == 'body':
            self.body = True
        if tag in VOID:
            if tag == 'img' and self.body:
                self.imgs.append(dict(attrs).get('src') or '')
            return
        self.stack.append(tag)
        if tag in SKIP:
            self.skip += 1
        if tag in BLOCK or self._nav_link(tag):
            self.cur = None

    def handle_startendtag(self, tag, attrs):
        if tag == 'img' and self.body:
            self.imgs.append(dict(attrs).get('src') or '')
        if tag in BLOCK:
            self.cur = None

    def handle_endtag(self, tag):
        if tag in VOID or tag not in self.stack:
            return
        while self.stack:
            t = self.stack.pop()
            if t in SKIP:
                self.skip -= 1
            if t in BLOCK or (t == 'a' and NAV & set(self.stack)):
                self.cur = None
            if t == tag:
                break

    def _nav_link(self, tag):
        return tag == 'a' and bool(NAV & set(self.stack[:-1]))

    def handle_data(self, d):
        if self.skip or not self.body or not d:
            return
        if self.cur is None:
            self.cur = []
            self.runs.append(self.cur)
        self.cur.append(d)


def runs_of(html):
    p = Runs()
    p.feed(html)
    p.close()
    return [''.join(r) for r in p.runs if ''.join(r).strip()], p.imgs


UA = 'visual-website-diff (+https://github.com/NHTanvir/visual-website-diff)'
CTX = None


def get(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=180, context=CTX) as r:
            raw, charset = r.read(), r.headers.get_content_charset() or 'utf-8'
            try:
                return r.status, raw.decode(charset, 'replace')
            except LookupError:
                return r.status, raw.decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        return e.code, ''
    except urllib.error.URLError as e:
        hint = ' -- a local HTTPS site with its own certificate? Add --insecure.' if 'CERTIFICATE' in str(e.reason).upper() else ''
        sys.exit(f'Cannot reach {url}: {e.reason}{hint}')


def words(t):
    return re.findall(r'\S+\s*|\s+', t)


def word_diff(old, new):
    ow, nw = words(old), words(new)

    def offsets(ws):
        p = [0]
        for w in ws:
            p.append(p[-1] + len(w))
        return p

    op, np_ = offsets(ow), offsets(nw)
    spans, gone = [], []
    for tag, a1, a2, b1, b2 in difflib.SequenceMatcher(None, [w.strip() for w in ow], [w.strip() for w in nw], autojunk=False).get_opcodes():
        if tag in ('replace', 'insert') and b2 > b1:
            spans.append([np_[b1], np_[b2 - 1] + len(nw[b2 - 1].rstrip())])
        if tag in ('replace', 'delete') and a2 > a1:
            gone.append([op[a1], op[a2 - 1] + len(ow[a2 - 1].rstrip())])
    return spans, gone


def key(path):
    return path.strip('/').replace('/', '__') or 'home'


def diff_page(old_runs, new_runs):
    entries, seen, nth = {}, {}, []
    for t in new_runs:
        nth.append(seen.get(t, 0))
        seen[t] = seen.get(t, 0) + 1

    def entry(k):
        if k not in entries:
            entries[k] = {'text': new_runs[k], 'nth': nth[k], 'spans': [], 'old': None, 'gone': [], 'removed': [], 'isNew': False}
        return entries[k]

    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, old_runs, new_runs, autojunk=False).get_opcodes():
        if tag == 'equal':
            continue
        olds, news, used = list(range(i1, i2)), list(range(j1, j2)), set()
        for k in news:
            best, score = None, 0.0
            for i in olds:
                if i in used:
                    continue
                r = difflib.SequenceMatcher(None, old_runs[i], new_runs[k], autojunk=False).ratio()
                if r > score:
                    best, score = i, r
            e = entry(k)
            if best is not None and score >= 0.5:
                used.add(best)
                e['old'] = old_runs[best]
                e['spans'], e['gone'] = word_diff(old_runs[best], new_runs[k])
                if not e['spans']:
                    e['spans'] = [[0, len(new_runs[k].rstrip())]]
            else:
                e['isNew'] = True
                e['spans'] = [[len(new_runs[k]) - len(new_runs[k].lstrip()), len(new_runs[k].rstrip())]]
        removed = [old_runs[i] for i in olds if i not in used and old_runs[i].strip()]
        if removed:
            anchor = news[0] if news else min(j1, len(new_runs) - 1)
            if anchor >= 0:
                entry(anchor)['removed'] += removed
    return list(entries.values())


def sitemap_paths(new, sitemap, limit, depth=0):
    """Page paths from a sitemap, following sitemap indexes (WordPress, Yoast, Next.js)."""
    out = []
    for loc in re.findall(r'<loc>\s*([^<\s]+)\s*</loc>', get(new + sitemap)[1]):
        path = re.sub(r'^https?://[^/]+', '', loc) or '/'
        if path.split('?')[0].endswith('.xml') and depth < 3:
            out += sitemap_paths(new, path, limit - len(out), depth + 1)
        else:
            out.append(path)
        if len(out) >= limit:
            break
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--new', required=True)
    ap.add_argument('--old', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--paths', help='file with one path per line, instead of the sitemap')
    ap.add_argument('--sitemap', default='/sitemap.xml', help='sitemap path on the new site')
    ap.add_argument('--max', type=int, default=500, help='stop after this many pages')
    ap.add_argument('--insecure', action='store_true', help='skip HTTPS certificate checks (local dev sites)')
    a = ap.parse_args()
    if a.insecure:
        global CTX
        CTX = ssl.create_default_context()
        CTX.check_hostname = False
        CTX.verify_mode = ssl.CERT_NONE
    new, old = a.new.rstrip('/'), a.old.rstrip('/')
    if a.paths:
        paths = [l.strip() for l in open(a.paths) if l.strip()]
    else:
        paths = sitemap_paths(new, a.sitemap, a.max)
    paths = list(dict.fromkeys(paths))[:a.max]
    if not paths:
        sys.exit('No pages: pass --paths, or serve a sitemap.xml on the new site.')
    os.makedirs(a.out, exist_ok=True)
    for path in paths:
        new_status, new_html = get(new + path)
        if new_status != 200:
            print(f'SKIPPED (HTTP {new_status})', path)
            continue
        old_status, old_html = get(old + path)
        new_runs, new_imgs = runs_of(new_html)
        if old_status != 200:
            data = {'newPage': True, 'entries': [], 'imgs': []}
            label = 'NEW PAGE'
        else:
            old_runs, old_imgs = runs_of(old_html)
            data = {'newPage': False, 'entries': diff_page(old_runs, new_runs), 'imgs': [s for s in new_imgs if s and s not in old_imgs]}
            label = len(data['entries'])
        with open(os.path.join(a.out, key(path) + '.json'), 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False)
        print(label, path)


if __name__ == '__main__':
    main()
