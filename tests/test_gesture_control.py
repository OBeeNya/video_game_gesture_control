"""GestureControl without a webcam, a virtual gamepad or a window."""
from types import SimpleNamespace
from unittest.mock import MagicMock

import cv2
import numpy as np
import pytest
import vgamepad as vg

import gesture_control
from gesture_control import GestureControl, input_queue

# Every gesture tasks/gesture_recognizer.task can report, apart from 'None'.
MODEL_GESTURES = {'Closed_Fist', 'Open_Palm', 'Pointing_Up', 'Thumb_Down',
                  'Thumb_Up', 'Victory', 'ILoveYou'}


@pytest.fixture
def control(monkeypatch):
    """A GestureControl built by the real __init__, with the hardware faked."""
    monkeypatch.setattr(gesture_control.ctk.CTkFrame, '__init__', lambda *a, **k: None)
    monkeypatch.setattr(GestureControl, 'pack', MagicMock())
    monkeypatch.setattr(GestureControl, 'configure', MagicMock())
    monkeypatch.setattr(gesture_control.ctk, 'CTkLabel', MagicMock())
    monkeypatch.setattr(gesture_control.vg, 'VDS4Gamepad', MagicMock())
    monkeypatch.setattr(gesture_control.cv2, 'VideoCapture', MagicMock())
    monkeypatch.setattr(gesture_control.threading, 'Thread', MagicMock())
    monkeypatch.setattr(gesture_control.time, 'sleep', lambda _: None)
    monkeypatch.setattr(gesture_control.ImageTk, 'PhotoImage', MagicMock())
    while not input_queue.empty():
        input_queue.get()
    return GestureControl(None)


def test_mapped_gestures_exist_in_the_model(control):
    assert set(control.keys['Right']) == MODEL_GESTURES
    assert set(control.keys['Left']) <= MODEL_GESTURES


def test_each_gesture_has_its_own_button(control):
    buttons = [b for hand in control.keys.values() for b in hand.values()]
    assert len(set(buttons)) == len(buttons)


def test_gesture_presses_then_releases_its_button(control):
    control._GestureControl__process_gesture('Right', 'ILoveYou')

    cross = vg.DS4_BUTTONS.DS4_BUTTON_CROSS
    calls = [(name, kwargs) for name, _, kwargs in control.gamepad.method_calls]
    assert calls == [('press_button', {'button': cross}), ('update', {}),
                     ('release_button', {'button': cross}), ('update', {})]
    assert input_queue.get_nowait() == 'Right ILoveYou'


def test_unmapped_gesture_does_nothing(control):
    control._GestureControl__process_gesture('Left', 'Victory')

    assert control.gamepad.method_calls == []
    assert input_queue.empty()


@pytest.mark.parametrize('x, y, expected', [
    (0.5, 0.0, (255, 0)),
    (1.0, 1.0, (0, 255)),
    (0.75, 0.5, (127, 127)),
    (0.2, 0.5, (128, 127)),  # outside the right half: x is centred
    (0.75, 1.2, (127, 128)),  # below the frame: y is centred
])
def test_left_joystick_follows_index_finger(control, x, y, expected):
    landmarks = [SimpleNamespace(x=0, y=0)] * 21
    landmarks[8] = SimpleNamespace(x=x, y=y)  # 8 = index finger tip

    control._GestureControl__process_left_joystick(landmarks)

    control.gamepad.left_joystick.assert_called_once_with(
        x_value=expected[0], y_value=expected[1])


def test_video_loop_runs_a_frame_through_the_real_model(control):
    frame = np.zeros((480, 640, 3), np.uint8)
    control.cap.isOpened.side_effect = [True, False]
    control.cap.read.return_value = (True, frame)

    control.start_video()
    control.recognizer.close()  # waits for the async result

    assert len(control.results) == 1
    assert control.results[0].gestures == []
    control.video_label.configure.assert_called_once()
    assert control.gamepad.method_calls == []
