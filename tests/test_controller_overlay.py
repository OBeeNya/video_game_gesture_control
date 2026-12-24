"""The controller picture: assets load, and input shows up on it."""
from unittest.mock import MagicMock

import pygame
import pytest

import controller_overlay
import gamepad_assets
from controller_overlay import ControllerOverlay
from gesture_control import input_queue


@pytest.fixture
def assets():
    loaded = gamepad_assets.PS4Assets()
    loaded.load()  # fails if any image is missing
    return loaded


def test_every_mapped_button_has_an_image(assets):
    names = {name for num, name in gamepad_assets.buttons.items()
             if isinstance(num, int) and name}
    for name in names:
        assert assets[name][1]['img'].get_width() > 0


def test_sticks_have_a_released_image(assets):
    for name in assets.analogs:
        assert 0 in assets[name]


def draw_one_frame(assets, monkeypatch, pressed=(), gesture=None):
    """Run the real drawing loop once, with a fake controller plugged in."""
    while not input_queue.empty():
        input_queue.get()
    if gesture:
        input_queue.put(gesture)

    overlay = ControllerOverlay.__new__(ControllerOverlay)
    overlay.asset_map = assets
    overlay.BUTTON_TRANSLATION = gamepad_assets.buttons
    overlay.image_label = MagicMock()
    overlay.controller = MagicMock()
    overlay.controller.get_numbuttons.return_value = 15
    overlay.controller.get_button.side_effect = lambda num: int(num in pressed)
    overlay.controller.get_axis.return_value = 0.0
    width, height = assets._base.get_size()
    overlay.screen = pygame.Surface((width + 10, height + 10))

    def stop(_):
        overlay.running = False

    monkeypatch.setattr(controller_overlay.pygame.event, 'get', lambda: [])
    monkeypatch.setattr(controller_overlay.pygame.time, 'delay', stop)
    monkeypatch.setattr(controller_overlay.ImageTk, 'PhotoImage', MagicMock())
    overlay.run_pygame()
    return pygame.image.tobytes(overlay.screen, 'RGB')


@pytest.mark.parametrize('button', [
    num for num, name in gamepad_assets.buttons.items()
    if isinstance(num, int) and name])
def test_pressed_button_changes_the_picture(assets, monkeypatch, button):
    idle = draw_one_frame(assets, monkeypatch)
    assert draw_one_frame(assets, monkeypatch, pressed={button}) != idle


def test_left_open_palm_lights_the_left_trigger(assets, monkeypatch):
    idle = draw_one_frame(assets, monkeypatch)
    assert draw_one_frame(assets, monkeypatch, gesture='Left Open_Palm') != idle
