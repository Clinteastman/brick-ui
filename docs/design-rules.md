# Design rules

The rules every look and every screen in brick-ui keeps. A pull request that breaks one needs a good reason, said
out loud.

## Looks

1. **A look only does what its real display could do.** A VFD lights phosphor segments through a mesh; it cannot
   show a photo in full colour. A blue dot-matrix LCD shows dots in a few shades of one colour; it cannot show red.
   So a look maps every colour to what its display could show, and nothing more.
2. **Colour pictures sit on top by default.** A full-colour picture is never forced through a look. `p.picture()`
   keeps it in its true colours, on top of the finished frame, like a printed label in front of the display. Only
   `in_look=True` draws it as part of the display.
3. **Text, dim text and accent stay at 3:1 contrast** against the background at every DIMMER step, in every look
   and COLOUR. Lower DIMMER steps dim until they reach that floor and stop. Rules and unlit marks may go dimmer.
   `tools/gallery.py` writes [`gallery/contrast.md`](../gallery/contrast.md), and the tests fail if any is below.
4. **The first COLOUR preset is the agreed one.** It is what a new user sees. Add new presets after it.
5. **DIMMER step 4 is the agreed level.** Lower steps dim the light, not the texture.
6. **A look is cheap per frame.** Slow things (mesh, masks, glass) are made once. Per frame: blits, fills and small
   smoothscales only, never pixel-by-pixel work in Python. Measure with `tools/bench.py` on the Brick.
7. **App screens never change for a look.** A new look works with every screen already written, because screens
   draw through the Painter in the house palette.

## Screens

1. **Draw through the Painter**, never `pygame.draw` on the screen. Drawing on your own picture surface is fine.
2. **End every frame with `p.finish()`**, then `pygame.display.flip()`.
3. **One accent.** `AMBER` marks the chosen item, titles, values that are on, box edges and things that went wrong.
   What goes well is said in white (`GOOD` is `INK`, `BAD` is `AMBER`).
4. **Picture colours are for pictures.** `BLUE`, `GREEN`, `RED` and the item colours are for line pictures, chips,
   stripes and big numbers, never for running text.
5. **Plain words.** Say what will happen ("Hold A for 2 seconds to install"), why a list is empty, and what to do
   next. Button hints at the bottom of every screen say what each button does here.
6. **Hold A for anything that cannot be undone** (`Hold` and `parts.hold_bar()`), or ask with `parts.question()`.
7. **Start + Select quits, everywhere.** Logo taps are the app's; logo plus another button is KNULLI's.
8. **Draw only when something changed.** Use the Pacer; mark a screen as moving only while it really moves.
9. **Text is placed by its top**, inside the margins `LEFT` and `RIGHT`, between `TOP` and `BOTTOM`. Long text is
   cut with "..." (`p.fit`) or wrapped (`p.wrap`), never squeezed.

## The library

1. **brick-ui is the only place shared UI work happens.** Apps never edit their vendored copy.
2. **Parts take plain data**, not app objects, so any app can use them.
3. **Every change keeps the tests and the gallery green.** New parts get a gallery scene.
4. **Plain English** in code comments, docs and on screen. No em dashes.
