# Buttons

`brick_ui.inputs` turns the Brick's controller (and a PC keyboard, for development) into button names, pressed
("down") and let go ("up"), with held buttons repeating.

```python
from brick_ui import inputs

keys = inputs.Inputs()          # held up, down, left, right, L2 and R2 repeat
keys.open()                     # find the controller (also done when one is plugged in)

now = time.monotonic()
pairs = [pair for event in pacer.events() for pair in keys.feed(event, now)] + keys.repeats(now)
for button in inputs.presses(pairs):      # only the "down"s, as names
    ...
```

`keys.feed(event, now)` gives a list of `(name, "down" | "up")` pairs for one pygame event. `keys.repeats(now)`
gives the repeats that are due. Call it every turn of your loop. `inputs.presses(pairs)` keeps only the names
pressed down, which is all most screens need.

## Button names

| Name | Brick | PC keyboard |
|---|---|---|
| `up` `down` `left` `right` | d-pad (hat), or the stick past 0.6 | arrow keys |
| `a` | A | Enter |
| `b` | B | Backspace |
| `x` | X | X |
| `y` | Y | Y |
| `l1` `r1` | L1, R1 | Q, E |
| `l2` `r2` | L2, R2 | minus, equals |
| `select` | SELECT | Tab |
| `start` | START | Space |
| `logo` | the menu button with the logo | L |
| `quit` | START + SELECT together | Esc, or closing the window |

`quit` also comes when the window is closed (a pygame `QUIT` event). Always handle it.

The Brick's two controller names number their buttons differently ("TRIMUI Brick Pro Controller" and "TRIMUI
Brick Controller"). `Inputs.open()` picks the right map from the controller's name; `inputs.button_map(name)`
gives it.

## How the buttons behave

- **Repeats.** A held button repeats: first after 0.4 s, then every 0.11 s. Which ones repeat is your choice:
  `Inputs(repeats=("up", "down"))`. The default is the d-pad, L2 and R2.
- **Start and Select act when let go.** So pressing both together (which quits) never also does what either does
  alone.
- **Logo.** KNULLI uses logo plus another button for its own things. So only a short tap of logo (under 0.6 s,
  nothing else pressed meanwhile) is the app's: it arrives as down then up when let go. Buttons pressed while logo
  is held go to KNULLI only; the app does not see them.
- **A direction held two ways** (hat, stick or keys) is let go only when the last one lets go.
- **`keys.reset()`** forgets everything held. Call it after the device wakes from sleep.
- **`keys.settle()`** stops repeats. Call it when the screen changes under a held button, so the repeat does not
  carry onto the new screen.
- **`keys.holding`** is True while any button is held.

## Hold to confirm

For something that cannot be undone, ask the user to hold A for 2 seconds.

```python
from brick_ui import Hold

hold = Hold()                       # A, 2 seconds (style.HOLD_S)
for name, what in pairs:
    if what == "down":
        hold.press(name, now)       # starts filling if it is A
    else:
        hold.release(name)          # letting go empties it
if hold.done(now):                  # True once, when held long enough
    install()
parts.hold_bar(p, hold.held(now), "install")      # draw the bar, 0 to 1
p.footer([("hold:a", "Install"), ("b", "Cancel")])
```

While A is held the bar fills, so draw with `moving=hold.since is not None` in the [Pacer](pacer.md).

## See also

[api.md](api.md#brick_uiinputs) for every argument. The keyboard on screen is in [parts.md](parts.md#the-keyboard).
