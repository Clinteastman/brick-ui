# Parts

`brick_ui.parts` holds the screen parts apps share. Each part is drawn from plain data (strings, tuples, small
dataclasses), not from app objects, so any app can use it. Every part draws through the Painter, so it shows in
every look. Text is placed by its top.

Pictures of every part, in every look, are in [`gallery/`](../gallery/): for example
[list](../gallery/plain/list.png), [settings](../gallery/plain/settings.png), [menu](../gallery/plain/menu.png),
[question](../gallery/plain/question.png), [toast](../gallery/plain/toast.png),
[items](../gallery/plain/items.png), [cards](../gallery/plain/cards.png), [grid](../gallery/plain/grid.png), [home](../gallery/plain/home.png),
[keyboard](../gallery/plain/keyboard.png), [confirm](../gallery/plain/confirm.png) and
[work](../gallery/plain/work.png).

Draw `p.header(...)` first, then the part, then `p.footer(...)`, then `p.finish()`.

## Lists

```python
from brick_ui.parts import Row

rows = [Row("Mellow Pad", "v2.1, saved today", "Now"), Row("Bass Station"), Row("Drum Kit")]
fits = parts.list_rows(p, rows, sel)      # how many rows a page holds: what L1 and R1 page by
```

- `Row(label, sub="", right="", colour=INK, right_colour=DIM, data=None)`. `sub` is a DIM second line shown only
  on the chosen row. `right` is a small tag on the right. `data` is yours.
- The chosen row is amber with ">" before it. The list keeps the cursor near the middle and says "3 more above,
  2 more below" when it does not all fit.
- `parts.empty(p, text, error=False)` says why a list is empty. With `error=True` it is amber and adds "Press A to
  try again".
- `parts.loading(p, x, y, t)` draws "Loading..." with counting dots.
- `parts.window(sel, count, fits)` gives the rows to show, if you draw your own list.

## Settings rows

```python
parts.settings(p, [("Sleep", "Never", "When the screen goes dark."), ("Sounds", "Off", "Clicks when you move.")],
               cursor)
```

Each row is `(name, value, what it does)`. The value is amber when on and DIM when it is "Off", "Never" or "Open".
Row spacing shrinks when there are more rows. For the shared LOOK, COLOUR, DIMMER and MESH rows, use
`settings.shown(display)` (see [settings.md](settings.md)).

## Boxes over the screen

Draw the screen under it first. These darken what is behind them.

| Part | Use |
|---|---|
| `parts.menu(p, title, rows, sel)` | A menu box. rows: `(label, value)`. |
| `parts.question(p, text, yes="Yes", no="No")` | A question with "A Yes  B No". |
| `parts.toast(p, message)` | A short message at the top, in an amber box. Show it for `style.TOAST_S` (5) seconds. |

All three return the box's `pygame.Rect`.

## Text blocks

`parts.sections(p, blocks, x, y, width, bottom, first=0)` draws blocks of `(text, colour)` with a gap between
them. A line `"label\tvalue"` puts the label in DIM and the value in a column. It returns `(lines shown, lines in
all)`, so you can scroll with `first`.

## Chips, items and cards

- `Chip(word, colour=DIM, filled=False)`: a small tag. Filled says something true now (new, beta, saved);
  outlined says what it is. `parts.draw_chips(p, x, y, right, chips)` draws a row of them.
- `Item(name, colour, version, by, chips, what, link, count, count_word, trend, picture, faded, starred)`:
  something to show as a row or a card.
- `parts.item_rows(p, items, sel)`: items as rows, the chosen one open with what it does and its link.
- `parts.item_cards(p, items, sel, cols=2, rows=1)`: items as cards, a page at a time, "3 of 201" bottom right.
- A long list (1,000 items) need not be made whole each frame: pass only a window of it with `first=` (where
  the window starts) and `total=` (the whole list's size). The notes and page count then count the whole list.
- `parts.item_row`, `parts.item_card` and `parts.thumb` draw one of each.

An item's picture is shown in true colours, on top of the look (see [pictures.md](pictures.md)).

## A grid of pictures to pick from

- `Pic(label, image=None, picture="", colour=AMBER, data=None)`: one tile. `image` is a PIL image or pygame
  surface, fitted to the tile in true colours; with none, the line picture named `picture` is drawn.
- `parts.picture_grid(p, pics, sel, cols=6, rows=3, top=TOP, bottom=BOTTOM, t=0.0)`: the tiles a page at a time,
  each name small under its picture, the chosen tile edged in its colour. A name too wide for one line goes on
  two, broken at spaces (then every tile keeps room for two lines, so the pictures stay one size); only a word
  too wide for the tile is cut with "...". "1 of 3" bottom right when there is more than one page.
- `parts.grid_move(sel, n, cols, button)`: the new `sel` for "left", "right", "up" or "down". Left and right step
  one tile and go on round the ends of rows; up and down move a row and stop at the first and last tile.

## The first screen

```python
from brick_ui.parts import Tile

tiles = [Tile("Discover", "lens", BLUE, "Find something new.", "201", "items"),
         Tile("Quit", "power", RED, "Back to KNULLI.")]
parts.home(p, tiles, sel, t)           # t: seconds, for the moving picture
```

Names down the left, the line pictures in a grid on the right (the chosen one bright and moving), and under a rule
the chosen name, what it does, and its count drawn big. `Tile(label, picture, colour, about, value, counts,
data)`; `picture` names a line picture (see [pictures.md](pictures.md)). The chosen picture moves, so draw this
screen with `moving=True` in the [Pacer](pacer.md).

## Hold, work and progress

- `parts.hold_bar(p, held, verb="go ahead")`: "Hold A for 2 seconds to ..." and a bar that fills. Use it with
  `Hold` (see [inputs.md](inputs.md#hold-to-confirm)).
- `parts.progress(p, x, y, width, done, total, note="")`: an amber bar with the percentage.
- `parts.work(p, status, done, total, warning, note, width)`: a work screen's left side: what it is doing, a bar,
  a warning.
- `parts.cell_map(p, states, ...)`: a grid of cells marked by state, with a legend (for example flash sectors read,
  written, the same, retried).
- `parts.more_note(p, above, below)`: "3 more above, 2 more below".

## The keyboard

```python
from brick_ui import KeyboardState, draw_keyboard
from brick_ui.keyboard import CANCEL, DONE

kb = KeyboardState(done_key="Search")
...
got = kb.press(button)          # DONE, CANCEL or None
...
p.header("Search")
draw_keyboard(p, kb, preview=["3 results"])
p.footer(kb.hints())
```

The d-pad moves, A types, B deletes (or cancels when empty), X deletes, Y types a space, Start is done.

## See also

[api.md](api.md#brick_uiparts) for every argument. [cookbook.md](cookbook.md) for whole screens.
