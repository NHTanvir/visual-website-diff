# Security

## Reporting a problem

Please report security problems privately with **Report a vulnerability** on the repository's Security tab, not in a public issue.

## What the tools expose

- `review_proxy.py` listens on 127.0.0.1 unless you pass `--host`. `--host 0.0.0.0` lets other machines on your network reach it.
- It serves files from `--review-dir` only and refuses paths outside that folder.
- It forwards every other request to `--target` unchanged, cookies included. Treat the proxy like the site behind it.
- Sharing the proxy with ngrok puts the new version of your site on the internet. Always protect the link with a password (the README shows how), and stop ngrok when the review is over.
- `--insecure` turns off HTTPS certificate checks. Use it only for your own local development sites.
