import pygame

from brick_ui import inputs
from brick_ui.inputs import FIRST, NEXT, PLAIN, PRO, Inputs, presses


def btn(n, down=True):
    return pygame.event.Event(pygame.JOYBUTTONDOWN if down else pygame.JOYBUTTONUP, button=n)


def key(k, down=True):
    return pygame.event.Event(pygame.KEYDOWN if down else pygame.KEYUP, key=k)


NUM = {name: n for n, name in PRO.items()}


def test_button_numbers():
    assert NUM["a"] == 6 and NUM["b"] == 5 and NUM["logo"] == 15
    assert PLAIN[5] == "a"
    assert inputs.button_map("TRIMUI Brick Controller") is PLAIN
    assert inputs.button_map("TRIMUI Brick Pro Controller") is PRO


def test_down_and_up():
    i = Inputs()
    assert i.feed(btn(NUM["a"]), 0) == [("a", "down")]
    assert i.feed(btn(NUM["a"], False), 0.1) == [("a", "up")]
    assert i.feed(btn(NUM["a"], False), 0.2) == []  # not held


def test_keyboard_maps_to_the_same_names():
    i = Inputs()
    assert i.feed(key(pygame.K_RETURN), 0) == [("a", "down")]
    assert i.feed(key(pygame.K_MINUS), 0) == [("l2", "down")]
    assert i.feed(key(pygame.K_ESCAPE), 0) == [("quit", "down")]
    assert i.feed(pygame.event.Event(pygame.QUIT), 0) == [("quit", "down")]


def test_repeats_default_and_chosen():
    i = Inputs()
    i.feed(key(pygame.K_DOWN), 0)
    i.feed(key(pygame.K_q), 0)  # l1: not a default repeat
    assert i.repeats(FIRST - 0.01) == []
    assert i.repeats(FIRST) == [("down", "down")]
    assert i.repeats(FIRST + NEXT / 2) == []
    assert i.repeats(FIRST + NEXT) == [("down", "down")]
    j = Inputs(repeats=("l1",))
    j.feed(key(pygame.K_q), 0)
    assert j.repeats(FIRST) == [("l1", "down")]


def test_start_and_select_act_when_let_go_and_together_quit():
    i = Inputs()
    assert i.feed(btn(NUM["start"]), 0) == []
    assert i.feed(btn(NUM["start"], False), 0.1) == [("start", "down"), ("start", "up")]
    assert i.feed(btn(NUM["start"]), 1) == []
    assert i.feed(btn(NUM["select"]), 1.1) == [("quit", "down")]
    assert i.feed(btn(NUM["select"], False), 1.2) == []
    assert i.feed(btn(NUM["start"], False), 1.3) == []  # neither acts alone after the chord
    assert i.feed(btn(NUM["select"]), 2) == []
    assert i.feed(btn(NUM["select"], False), 2.1) == [("select", "down"), ("select", "up")]


def test_logo_only_a_short_tap_alone():
    i = Inputs()
    assert i.feed(btn(NUM["logo"]), 0) == []
    assert i.feed(btn(NUM["logo"], False), 0.2) == [("logo", "down"), ("logo", "up")]
    i.feed(btn(NUM["logo"]), 1)
    assert i.feed(btn(NUM["logo"], False), 2) == []  # held: KNULLI's
    i.feed(btn(NUM["logo"]), 3)
    i.feed(btn(NUM["a"]), 3.1)  # logo + another button: KNULLI's
    assert i.feed(btn(NUM["logo"], False), 3.2) == []


def test_hat_and_stick():
    i = Inputs()
    assert i.feed(pygame.event.Event(pygame.JOYHATMOTION, value=(0, 1)), 0) == [("up", "down")]
    assert i.feed(pygame.event.Event(pygame.JOYHATMOTION, value=(1, 0)), 0.1) == [("up", "up"), ("right", "down")]
    assert i.feed(pygame.event.Event(pygame.JOYAXISMOTION, axis=1, value=0.5), 0) == []
    assert i.feed(pygame.event.Event(pygame.JOYAXISMOTION, axis=1, value=0.9), 0) == [("down", "down")]
    assert i.feed(pygame.event.Event(pygame.JOYAXISMOTION, axis=1, value=0.1), 0) == [("down", "up")]


def test_settle_and_reset():
    i = Inputs()
    i.feed(key(pygame.K_DOWN), 0)
    i.settle()
    assert i.repeats(10) == []
    assert i.feed(key(pygame.K_DOWN, False), 11) == [("down", "up")]  # still let go normally
    i.feed(key(pygame.K_UP), 12)
    i.reset()
    assert not i.holding
    assert i.feed(key(pygame.K_UP, False), 13) == []


def test_presses():
    assert presses([("a", "down"), ("a", "up"), ("b", "down")]) == ["a", "b"]


def test_pad_removed_releases_everything():
    i = Inputs()
    i.feed(btn(NUM["a"]), 0)
    i.feed(pygame.event.Event(pygame.JOYHATMOTION, value=(0, 1)), 0)
    i.feed(pygame.event.Event(pygame.JOYDEVICEREMOVED, instance_id=0), 0.1)
    assert not i.holding and i.repeats(5) == []


def test_hat_and_stick_on_the_same_direction():
    i = Inputs()
    assert i.feed(pygame.event.Event(pygame.JOYHATMOTION, value=(0, 1)), 0) == [("up", "down")]
    assert i.feed(pygame.event.Event(pygame.JOYAXISMOTION, axis=1, value=-0.9), 0.1) == []
    assert i.feed(pygame.event.Event(pygame.JOYAXISMOTION, axis=1, value=0.0), 0.2) == []  # hat still holds up
    assert i.repeats(FIRST) == [("up", "down")]
    assert i.feed(pygame.event.Event(pygame.JOYHATMOTION, value=(0, 0)), 1) == [("up", "up")]


def test_buttons_with_logo_held_are_knullis():
    i = Inputs()
    i.feed(btn(NUM["logo"]), 0)
    assert i.feed(btn(NUM["a"]), 0.1) == []
    assert i.feed(btn(NUM["a"], False), 0.2) == []
    assert i.feed(btn(NUM["logo"], False), 0.3) == []
    assert i.feed(btn(NUM["a"]), 1) == [("a", "down")]
