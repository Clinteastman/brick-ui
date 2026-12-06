# DIMMER

The DIMMER has 4 steps, like the dimmer button on an old hi-fi. Step 4 is the agreed level. Lower steps dim the
light but keep the texture (the mesh, the dots).

| Step | Light (brightest parts) |
|---|---|
| 1 | 0.45 |
| 2 | 0.6 |
| 3 | 0.78 |
| 4 | 1.0 (the agreed level) |

Contact sheets of every screen at each step: [plain](../gallery/plain/dimmer-1.png),
[VFD](../gallery/vfd/dimmer-1.png), [dot-matrix](../gallery/dotmatrix/dimmer-1.png) (step 1; change the number
for the others).

## In code

```python
look = looks.make("vfd", dimmer=2)
look.set_dimmer(3)                         # in place; only the colour cache is cleared
looks.next_dimmer(4)                       # 1: round from the top back to 1, as the hi-fi button does
looks.DIMMER_STEPS, looks.DIMMER_TOP       # {1: 0.45, 2: 0.6, 3: 0.78, 4: 1.0}, 4
```

A one-button DIMMER, saved for every app:

```python
display.set("dimmer", looks.next_dimmer(display.dimmer))
look = display.apply(look)
```

## Text never gets too dim

Lower steps dim bright parts more than dark ones (the factor is `light ** brightness`). And no text, dim text or
accent ever drops below **3:1** contrast with the background, in any look, COLOUR or step: a lower step dims until
it reaches that floor and stops there. Rules and unlit marks may dim further.

3:1 is the WCAG ratio for large text. The pixel letters are large and bold (the body size is 21 px high with 3 px
strokes). [`gallery/contrast.md`](../gallery/contrast.md) lists every look x COLOUR x DIMMER, and the tests fail if
any is below the bar.

## Saving battery

The DIMMER changes how bright the drawing is. It does not change the Brick's own backlight, and its effect on the
battery has not been measured yet (the settings row's help text says "Lower saves battery"). The measured big
wins are the [Pacer](pacer.md) (draw nothing when still) and the rules in
[speed-and-battery.md](speed-and-battery.md).
