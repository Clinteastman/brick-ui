# A pinned copy in your app

brick-ui is the only place shared UI work happens. Each app keeps its own copy of the `brick_ui` folder, so:

- it runs alone on the Brick, with nothing else to install but pygame,
- updating one app never changes another,
- anyone can see which brick-ui an app runs.

## Sync

```
python tools/sync.py ../my-app                                  # copy into my-app/brick_ui
python tools/sync.py ../my-app --into vendor/brick_ui           # or a folder of your choice inside the app
```

The copy goes beside your app's `main.py` by default, so `from brick_ui import ...` works. With `--into
vendor/brick_ui`, put `vendor/` on your app's import path.

The `.py` files are copied with LF line endings, and the [native core](native.md)'s source and libraries
(`native/*.c`, `*.so`, `*.dll`) byte for byte. Files brick-ui no longer has are removed from the copy, but only
the ones the last sync put there.

## VENDORED.json

Beside the copy, `VENDORED.json` says:

```json
{
  "package": "brick_ui",
  "version": "0.4.0",
  "commit": "<the brick-ui commit, with -dirty if brick_ui had changes not committed>",
  "synced": "<the date>",
  "from": "https://github.com/Clinteastman/brick-ui",
  "files": {"__init__.py": "<sha256>", "...": "..."}
}
```

## Check

```
python tools/sync.py ../my-app --check
```

Exit 0 when the copy matches its stamp, 1 when a file was changed, removed or added, or the stamp is missing. A
CRLF checkout of the copy is not counted as an edit. Run it in your app's tests or CI.

## Never edit the copy

If your app needs a change, a fix or a new part, make it in brick-ui (a pull request here), then sync. A copy with
local edits is not overwritten: sync stops and lists them. `--force` overwrites anyway, losing the edits.

Things your app may add without editing the copy:

- your own line pictures, with `@pictures.picture("name")` in your app's code,
- your own parts, as functions in your app that draw through the Painter,
- your own colours for line pictures and chips.

New looks and COLOUR presets belong in brick-ui, so every app gets them (see [cookbook.md](cookbook.md)).
