# Contributing

Thanks for helping. The most useful bug report includes the URL of a page, or a small HTML example, where a change was missed or marked wrongly.

## Run the tests

```bash
python3 -m unittest discover -s tests -v
node --check skills/visual-website-diff/scripts/mark.js
```

The tests serve the demo site in `examples/demo-site`, run `pagediff.py` on it, and check what `review_proxy.py` serves.

## Keep the two block rules in step

`pagediff.py` and `mark.js` split a page into blocks with the same rules: the `BLOCK` and `SKIP` tag lists, and menu links inside `nav`, `header` and `footer` counting as blocks of their own. Change one and change the other, or the browser will not find the changes the diff recorded.

## Rebuild the live demo

`docs/demo/` is built from `examples/demo-site` and the scripts. After changing either, run:

```bash
python3 tools/build_pages_demo.py
```

The CI fails when `docs/demo/` is out of date.

## Pull requests

- One change per pull request, with a test that fails without it.
- Python: the standard library only, and Python 3.9 or newer.
- `mark.js`: plain browser JavaScript and ASCII only. Write any other character as a `\u` escape, so the script reads the same on pages in any encoding.
