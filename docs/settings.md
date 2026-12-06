# The settings file

LOOK, COLOUR (one per look), DIMMER and MESH (VFD's hex mesh) are saved in **one file shared by every brick-ui
app**. Choosing VFD in one
app shows VFD in the others.

## Where it lives

| Where | Path |
|---|---|
| On the Brick (when `/userdata/system` exists) | `/userdata/system/brick-ui/settings.json` |
| On a PC | `~/.brick-ui/settings.json` |
| Anywhere, for tests | the path in the `BRICK_UI_SETTINGS` environment variable (wins over both) |

`settings.path()` gives the path in use. Run the examples and tests with `BRICK_UI_SETTINGS` pointing at a
scratch file so they do not change your own choice.

## What is in it

```json
{"look": "vfd", "mesh": "bold", "dimmer": 4, "colour": {"vfd": "bluegreen", "dotmatrix": "blue"},
 "apps": {"my-app": {"look": "dotmatrix", "dimmer": 3, "colour": {"dotmatrix": "green"}}}}
```

- `look`, `dimmer`, `colour`, `mesh`: the shared choice. `colour` holds one preset per look. `mesh` is VFD's hex
  mesh: `bold` (the default, easiest to see) or `fine`; it is kept while another look is shown.
- `apps`: apps that keep their own choice ("This app only"). An app's entry wins over the shared one, for that
  app only.

Missing or broken values are safe: a missing file, bad JSON, an unknown DIMMER step, an unknown COLOUR or an unknown MESH all
give the defaults (plain, step 4, the agreed preset, bold). A look this copy of brick-ui does not know (a newer app chose it)
shows as plain, and the file keeps the name so the newer app still finds it.

The file is written whole to a temporary file, flushed to the card and renamed over the old one, so a crash or a
flat battery never leaves half a file. Before each change the file is read again, so
another app's changes are kept. On a read-only card the save fails quietly: `display.unsaved` is True, the choices
are kept in memory until the app quits, and `reload()` does not throw them away.

## In code

```python
from brick_ui import settings

display = settings.Settings("my-app")   # your app's name: only used for "This app only"
look = display.look()                   # the look the file asks for
display.look_name, display.dimmer, display.colour()      # "vfd", 4, "bluegreen"
display.set("dimmer", 3)                # change one value and save
display.set_app_only(True)              # keep this app's own choice from now on
display.reload()                        # read the file again (another app may have changed it)
look = display.apply(look)              # the look the settings now ask for
```

`apply(look)` returns the same look object with its DIMMER and COLOUR set when the LOOK is the same, so nothing is
made again. Only a new LOOK or a new MESH makes a new object. After it, set `p.look = look` and call `pacer.set_look(look)`.

## The settings rows

brick-ui gives the rows for a settings screen, and handles the buttons on them:

```python
rows = settings.shown(display)          # LOOK, COLOUR, DIMMER, (MESH,) This app only: (name, value, what it does)
parts.settings(p, rows, cursor)

if settings.press_row(display, rows[cursor][0], button):  # left, right or A on that row; True if it changed
    look = display.apply(look)
```

The MESH row is there only while the look is VFD, so the number of shared rows changes with the look: add rows of
your own after `len(settings.shown(display))` of them, worked out each time.

Before 0.6.2 there were four fixed rows: `settings.rows(display)`, `len(settings.ROWS)` and
`settings.press(display, index, button)` still give and press those four (no MESH), so an app written that way
keeps working; move it to `shown()` and `press_row()` to offer MESH. A full screen is in
[`examples/settings_screen.py`](../examples/settings_screen.py) and in
[cookbook.md](cookbook.md#a-settings-screen).

Keep your app's own settings in your app's own file. The shared file is only for the display.
