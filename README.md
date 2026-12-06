# Visual Website Diff

**See every changed word between two versions of a website, highlighted on the live page, with the old text right underneath.**

[![Tests](https://github.com/NHTanvir/visual-website-diff/actions/workflows/test.yml/badge.svg)](https://github.com/NHTanvir/visual-website-diff/actions/workflows/test.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-yellow.svg)](LICENSE)
[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-SKILL.md-111111.svg)](skills/visual-website-diff/SKILL.md)
[![Claude Code plugin](https://img.shields.io/badge/Claude%20Code-plugin-D97757.svg)](#install)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3776AB.svg)](#quick-start)
[![Dependencies: none](https://img.shields.io/badge/dependencies-none-2ea44f.svg)](#how-it-works)

Visual Website Diff is an open-source Agent Skill for Claude Code that compares every page of two versions of a website and highlights each changed word on the live new site, with the old text shown underneath. Send the result as one link, and a client, boss or teammate can review every content change without reading a code diff.

**[▶ Try the live demo](https://nhtanvir.github.io/visual-website-diff/demo/)** · [Install](#install) · [How it works](#how-it-works) · [FAQ](#faq)

![A café menu page reviewed with Visual Website Diff: changed prices highlighted in yellow with the old prices struck through in black boxes underneath, a new menu item, a removed one, and a Prev/Next bar at Change 2/4](docs/img/hero.png)

## Why

Website changes usually get reviewed in the wrong place.

- **A code diff** shows source files, not what visitors read. Text that comes from templates, a CMS or translation files never shows up the way it reads on the page.
- **Screenshot tools** (visual regression testing) compare pixels. A one-word edit and a one-pixel shift look the same, and nobody sees the old wording.
- **Two browser tabs** turn every page into a game of spot the difference.

Visual Website Diff puts the review on the page itself: yellow on what changed, the old text in a box right below it, and Prev/Next buttons that walk through every change on the site.

## What reviewers see

- **Yellow** on new or changed words only. The rest of the page stays as it is.
- **A black box under each change:** `▲ OLD TEXT` with the removed words struck through in red, `▲ NEW — not on the page before`, or `REMOVED HERE` where text was deleted.
- **A NEW PAGE banner** on pages the old version does not have.
- **An outline** around images whose file changed.
- **‹ Prev · Change 2/4 · Next ›** at the bottom right. Each change has its own link, such as `/pricing/#change-3`, to send to someone.
- Collapsed sections that hide a change are opened.

![Walk-through of the demo: the home, menu and visit pages with their changes marked, then a new catering page flagged NEW PAGE](docs/img/demo.gif)

## Quick start

Try it on the demo site in about a minute. You need Python 3.9 or newer and nothing else.

```bash
git clone https://github.com/NHTanvir/visual-website-diff
cd visual-website-diff

# 1. Run the old and the new version of the demo site
python3 -m http.server 8801 -d examples/demo-site/old &
python3 -m http.server 8802 -d examples/demo-site/new &

# 2. Compare every page
python3 skills/visual-website-diff/scripts/pagediff.py \
  --new http://localhost:8802 --old http://localhost:8801 --out review/pages
cp skills/visual-website-diff/scripts/mark.js review/

# 3. Serve the new version with the changes marked
python3 skills/visual-website-diff/scripts/review_proxy.py \
  --target http://localhost:8802 --review-dir review --port 8790
```

Step 2 prints the changes it found on each page:

```
3 /
5 /menu/
2 /visit/
NEW PAGE /catering/
```

Open <http://localhost:8790> and click through the site. For your own site, swap the two URLs for your old and new versions: production and staging, `main` and your branch, or a backup and the edited site.

## Install

### Claude Code (plugin)

```
/plugin marketplace add NHTanvir/visual-website-diff
/plugin install visual-website-diff@visual-website-diff
```

### Claude Code, Codex, Cursor, Gemini CLI, GitHub Copilot and more (GitHub CLI)

```bash
gh skill install NHTanvir/visual-website-diff visual-website-diff --agent claude-code --scope user
```

Change `--agent` to `codex`, `cursor`, `gemini-cli`, `github-copilot` or another agent; `gh skill install --help` lists them all.

### skills CLI

```bash
npx skills add NHTanvir/visual-website-diff
```

### By hand

```bash
git clone https://github.com/NHTanvir/visual-website-diff
cp -r visual-website-diff/skills/visual-website-diff ~/.claude/skills/
```

## Use it

Ask in plain words:

- "Show my client what changed between staging and production."
- "Compare my branch with main and make a review link for my boss."
- "Highlight everything that changed on the site since the content edit."

The agent runs both versions, compares every page, checks that each change was found on its page, and gives you the review link. When you share it, the link is protected with a password.

## How it works

1. **`pagediff.py`** reads the sitemap (or a list of paths) and fetches every page from both versions. It splits the text visitors read into blocks (paragraphs, headings, list items, table cells, menu links), diffs them word by word, and writes one small JSON file per page.
2. **`review_proxy.py`** serves the new version through a local proxy that adds one `<script>` tag to each HTML page. Your site's code is never touched.
3. **`mark.js`** runs in the reviewer's browser. It finds each changed block on the live page, highlights the changed words with the [CSS Custom Highlight API](https://developer.mozilla.org/en-US/docs/Web/API/CSS_Custom_Highlight_API) without rewriting the page, and adds the old-text boxes and the Prev/Next bar. When the page re-renders (React hydration, client-side navigation), the marks are drawn again.

No packages, no build step, no account: the scripts use only the Python standard library, and `mark.js` is plain browser JavaScript.

## Compared with other tools

| | Visual Website Diff | Percy, Chromatic, Applitools | BackstopJS, Playwright screenshots | Visualping, changedetection.io | Diffchecker |
|---|---|---|---|---|---|
| Compares | The words visitors read | Screenshots | Screenshots | One URL over time | Text you paste in |
| Old text shown on the live page | Yes | No | No | No | No |
| Built for | Reviewing content changes with anyone | UI regression testing in CI | UI regression testing | Alerts when a page changes | Comparing two texts |
| Catches layout and styling changes | No | Yes | Yes | Partly | No |
| Setup | Python 3 | Account and SDK | Node and a config file | Account, or self-hosted | None |
| Price | Free, MIT | Free tier, then paid | Free, open source | Free tier, or free self-hosted | Free tier |

If layout matters as much as wording, use Visual Website Diff together with a screenshot tool, not instead of one.

## FAQ

### How do I compare two versions of a website?

Run both versions, for example production and staging, or `main` and your branch. Then run `pagediff.py --new <new-url> --old <old-url> --out review/pages`. It compares every page in the sitemap and prints the number of changes on each. Serve the review with `review_proxy.py` to see each change marked on the page. With the skill installed, ask your agent to "compare staging with production" and it runs these steps for you.

### How do I show a client what changed between staging and production?

Make the review, then share the proxy through [ngrok](https://ngrok.com) with a password of 8 to 128 characters:

```bash
cat > review-auth.yml <<'YAML'
on_http_request:
  - actions:
      - type: basic-auth
        config:
          credentials:
            - "review:CHOOSE-A-PASSWORD"
YAML
ngrok http 8790 --traffic-policy-file review-auth.yml
```

Send the client the link and the password. They see the new site with every change marked and step through with Prev/Next; nothing needs installing on their side.

### Does it work with WordPress, Next.js, Laravel or a static site?

Yes, with any site whose pages contain their text in the HTML the server sends: WordPress, WooCommerce, Next.js server-rendered and static pages, Laravel, Django, Rails, Hugo, Jekyll, Astro and plain HTML. For WordPress, point it at the core sitemap with `--sitemap /wp-sitemap.xml` (Yoast SEO: `/sitemap_index.xml`); sitemap indexes are followed. A page whose text is built entirely in the browser (a client-rendered single-page app) is not supported yet.

### Does it change my website's code?

No. The proxy adds the overlay on the way to the browser. If you would rather review on your own dev server, you can add one script tag instead and take it out after the review; [SKILL.md](skills/visual-website-diff/SKILL.md#without-the-proxy) shows how.

### Is the shared link private?

Only with a password, so always add the policy above. The link stops working when you stop ngrok or turn off the computer. The proxy itself listens on your own machine only (127.0.0.1).

### What changes does it not catch?

- Layout, styling and colour changes. Use a screenshot tool for those.
- Text that JavaScript adds after the page loads.
- Text inside images. Images whose file changed are outlined, not compared.
- Pages missing from the sitemap or from your list of paths.
- Pages behind a login: it compares what a logged-out visitor sees.

### Is this visual regression testing?

No. Visual regression tools compare screenshots pixel by pixel to catch broken layouts. Visual Website Diff compares the words on each page and shows the old wording in place, for reviewing content: copy edits, prices, legal text, translations and migrations.

### Do I need Claude to use it?

No. The three scripts run on their own, as the [quick start](#quick-start) shows. The skill teaches Claude Code, or another agent that reads Agent Skills, to run them for you, check that every change was found, and set up the password-protected link.

### Which AI agents can use it?

Claude Code, as a plugin or a skill, and every agent that reads the open [Agent Skills](https://agentskills.io) format (`SKILL.md`). `gh skill install` puts it in place for Codex, Cursor, Gemini CLI, GitHub Copilot and many others.

### Which browsers show the marks?

Current Chrome, Edge, Firefox and Safari. In an older browser without the CSS Custom Highlight API, the old-text boxes and Prev/Next still work, without the yellow.

## Security

The proxy listens on 127.0.0.1, serves only the files in your review folder, and refuses paths outside it. Sharing through ngrok puts the new version of your site on the internet, so always set a password. See [SECURITY.md](SECURITY.md) to report a problem.

## Contributing

Bug reports and pull requests are welcome; [CONTRIBUTING.md](CONTRIBUTING.md) explains how to run the tests. Ideas on the list: client-rendered apps through a headless browser, a side-by-side mode, and image comparison.

## License

[MIT](LICENSE) © NHTanvir. If you use it in research or writing, GitHub's **Cite this repository** button gives a ready citation.
