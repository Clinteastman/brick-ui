# Contributing

Thank you for helping. brick-ui is the one place shared UI work for Brick apps happens: if your app needs a part,
a fix or a speed-up, it goes here, and apps take it with the next sync.

## Set up

```
python -m venv .venv
.venv/Scripts/python -m pip install pygame==2.5.2 pytest pillow numpy     # .venv/bin/python on Linux and macOS
```

The package itself needs only pygame. Pillow and numpy are for the tests.

## Tests

```
.venv/Scripts/python -m pytest
```

Everything runs headless (`SDL_VIDEODRIVER=dummy`), on any desktop. The tests cover the parts, the looks, the
settings file, the buttons, the Pacer, sync, the gallery and contrast, every example (run for a few frames in every
look), and the docs (snippets match the examples, links resolve, every public name is in `docs/api.md`, no em
dashes).

So when you change the library:

- a new public function or class needs a line in [docs/api.md](docs/api.md),
- a changed example needs its snippets in the docs updated (the test names the page),
- a new part needs a scene in `tools/gallery.py`.

## The gallery and the contrast bar

```
.venv/Scripts/python tools/gallery.py
```

It draws every scene in every look into `gallery/`, contact sheets at every DIMMER step, every COLOUR, and
[`gallery/contrast.md`](gallery/contrast.md). It exits 1 if any text, dim text or accent is below **3:1** contrast
against the background in any look x COLOUR x DIMMER. Look at the pictures, and commit the changed ones with your
change.

## Adding a look

1. Write a `Look` subclass in `brick_ui/looks/<name>.py`: `name`, `title`, `PRESETS` (the first is the agreed
   one), `map_colour()` (use `floored()` for text colours), `finish()`, and `through()` if `finish()` darkens.
2. Make slow things once in `prepare()`. Per frame: blits, fills and small smoothscales only.
3. Add it to `LOOKS` in `brick_ui/looks/__init__.py`.
4. Run the gallery and the tests. Run `tools/bench.py` on the Brick and put the numbers in the pull request.
5. Keep [the design rules](docs/design-rules.md): only what the real display could do.

A worked look is in [`examples/custom_look.py`](examples/custom_look.py), and the steps in
[docs/cookbook.md](docs/cookbook.md#add-a-new-look).

## Style

- Plain, short English in code, comments, docs and on screen. No em dashes anywhere.
- Match the code around you. Parts take plain data, not app objects.
- Draw through the Painter. Keep per-frame work cheap.

## Pull requests

- One change per pull request, with what it does and how you checked it (tests, gallery, bench numbers if a look
  changed).
- Review is by Codex: comment `@codex review` on the pull request. A pull request merges after a clean Codex review
  of its latest commit, with its findings dealt with. Any later commit needs a new review.
- Bump `__version__` in `brick_ui/__init__.py` and add a [CHANGELOG.md](CHANGELOG.md) entry when cutting a
  version; apps then sync with `tools/sync.py`.

By contributing you agree your work is under the MIT licence (see [LICENSE](LICENSE)).
