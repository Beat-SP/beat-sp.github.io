# Beat-SP homepage

Live at https://beat-sp.github.io

- `index.html`: the homepage, with the compounding animations and goal calculator. No build step.
- `stock-*.html` and `status.json`: generated daily. Don't edit them by hand.
- `analytics.js`: Google Analytics, loaded only after a visitor accepts. `privacy.html` explains it.
- `nav.css`: the menu bar shared by every page.
- `scripts/update_pages.py`: checks the newest dated reports and copies them in:
  `python3 -I scripts/update_pages.py SOURCE_FOLDER`

For education only, not investment advice.
