# Contributing

Issues, ideas and fixes are welcome. The platform is at an early stage, so the most useful thing now is a comment on the [design](docs/design.md).

## Before you open a pull request

- Run the checks in the container, which has KiCad and everything else they need: `docker build -t tuple .`, then `docker run --rm -v "$PWD":/work tuple python3 -m pytest -n auto`. Say in the PR what you ran and what passed.
- Don't commit generated outputs (`out/`, `out_cache/`); releases carry those.

## Licensing of contributions

The keyboard designs here are CC BY-NC-SA 4.0, and edulpn may offer kits or license the designs commercially. So that contributions can be part of that, opening a pull request means you agree that:

1. your contribution is your own work (or you have the right to submit it);
2. it is licensed to everyone under the same terms as the files it changes (CC BY-NC-SA 4.0 for the designs, MIT for the generic helpers); and
3. you also grant edulpn a perpetual, worldwide, non-exclusive, royalty-free license to use, modify, sublicense and commercially exploit your contribution as part of Tuple, including under other licenses.
