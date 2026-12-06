# The Painter

`Painter` is how every screen draws. It holds the screen surface and the current look. Every colour you give it
goes through the look (`look.colour()`), so the same screen code shows correctly in plain, VFD and dot-matrix.

```python
from brick_ui import Painter, looks

p = Painter(screen, looks.make("vfd"))
p.header("Saved", right="9 firmwares")     # clears the screen, draws the title and its rule
p.text(40, 120, "Hello")                    # text, its top at y = 120
p.footer([("a", "Open"), ("b", "Back")])   # button hints at the bottom
p.finish()                                  # the look over the frame; always last
pygame.display.flip()
```

## The rules

- **Draw through the Painter**: `p.text`, `p.rect`, `p.line`, `p.lines`, `p.circle`, `p.polygon`, `p.fill`.
  `pygame.draw` on the screen skips the look, so in VFD or dot-matrix the colour comes out wrong.
- **End every frame with `p.finish()`**, not `look.finish()`. It lays the look over the frame and then puts colour
  pictures and kept parts back on top.
- **When the look changes**, set `p.look = look`. The Painter keeps its text cache; colours are mapped again.
- Colours are the house palette from `brick_ui.style`: `INK` (text), `DIM` (second lines, help), `AMBER` (the one
  accent), `LINE` (rules, unlit marks), `BG` (black). Picture colours (`BLUE`, `GREEN`, `RED`) are for line
  pictures and chips, not running text.

## Text

The letters are a 5 x 7 pixel alphabet in capitals, at three sizes: `p.small` (2 px a pixel, 14 px high), `p.body`
(3 px, 21 px high, the default) and `p.big` (4 px, 28 px high). Text the pixel letters cannot show (other
scripts) falls back to DejaVu Sans if the system has it.

| Call | Does |
|---|---|
| `p.text(x, y, text, font=None, colour=INK, right=False, centre=False, middle=False)` | Draws text with its top at y. `right` and `centre` place it by its right edge or middle; `middle=True` places it by its middle line. Returns its width. |
| `p.width(text, font=None)` | How wide text is. |
| `p.fit(text, width, font=None)` | Cuts text with "..." to fit. Never squeezes. |
| `p.wrap(text, width, font=None)` | Lines no wider than width. |
| `p.lines_cut(text, width, font, most)` | Wrapped, at most `most` lines, the last ending "..." if there was more. |

`font` may be a `Letters` (`p.small`, `p.body`, `p.big`) or a pixel size (2, 3, 4, or any other whole number).

In the dot-matrix look, text is moved onto the 5 px dot grid so each letter pixel lands on whole dots, and the
letters are bigger: sizes 2 and 3 use a 3 x 5 alphabet (20 px a letter, 25 px tall), size 4 the 5 x 7 one at one
dot a pixel (30 px a letter, 35 px tall). Lines, box edges and rings are drawn as whole dots too (at least one dot
thick). You do not need to do anything for this, but leave room: text that fits in plain may be cut ("...") here.

## Shapes

| Call | Does |
|---|---|
| `p.fill(colour=BG)` | Fills the whole screen. |
| `p.rect(colour, rect, width=0)` | A rectangle; filled when width is 0. |
| `p.line(colour, a, b, width=2)` | A line. |
| `p.lines(colour, points, width=2, closed=False)` | Joined lines. |
| `p.circle(colour, centre, radius, width=0)` | A circle. |
| `p.polygon(colour, points, width=0)` | A polygon. |
| `p.ghost_polygon(points)` | An unlit segment, in the look's own ghost grey. |
| `p.rule(y, x0=LEFT, x1=RIGHT)` | A 2 px rule in `LINE`. |
| `p.box(rect, edge=AMBER)` | A black box with a 2 px edge. |
| `p.darken()` | Darkens the whole screen, for a box drawn over it (menus and questions do this). |

## The frame every screen shares

| Call | Does |
|---|---|
| `p.header(title, colour=AMBER, right="", step=None, trail=(...))` | Clears the screen, draws the title. With `step`, a step trail (for example Download > Check > Install) on the right. |
| `p.title(title, colour=AMBER, right="", room=None)` | Only the title, its bar and rule. |
| `p.footer(hints)` | Button hints after a rule: `[("a", "Open"), ("b", "Back")]`. `"hold:a"` shows HOLD A, `"logo"` draws the logo mark, an empty button shows the words alone. |
| `p.scrollbar(x, y, height, top, shown, total)` | A thin scroll bar, only when not everything fits. |
| `p.logo(x, y, colour=INK)` | The three-circle mark of the Brick's menu button. |

The screen layout lives in `brick_ui.style`: margins `LEFT` 40 and `RIGHT` 984, the body from `TOP` 96 to
`BOTTOM` 700, the hints' rule at `FOOT_RULE` 712.

## Pictures

| Call | Does |
|---|---|
| `p.picture(img, box, in_look=False)` | A PIL image or pygame surface, fitted in box. By default it keeps its true colours, on top of the look. |
| `p.keep(rect)` | Keeps a part already drawn out of the look. |

See [pictures.md](pictures.md).

## See also

[api.md](api.md#brick_uipainter) for every argument, [parts.md](parts.md) for the parts built on the Painter.
