# Gesture control

Windows desktop app: the webcam sees a hand gesture, MediaPipe recognises it, and
a virtual PS4 controller presses the matching button. A second panel draws the
controller live.

- `app.py`: window, start-up and cleanup
- `gesture_control.py`: webcam loop, gesture → button map (`self.keys`), left stick
- `controller_overlay.py`: draws the controller with pygame inside the Tk window
- `gamepad_assets.py`: button numbers, images and their pixel positions
- `imports.py`: every third-party and stdlib import, shared by the other files

## Commands

Python 3.10–3.12 (3.13 has no wheels for the pinned packages).

Run the app (Windows, Git Bash, webcam and ViGEmBus driver needed):

```
python -m venv env    # first time only; `make setup` needs it to exist
make setup
make launch           # runs in the background and hides errors
env/Scripts/python app.py    # same, with errors visible
```

Test and lint, exactly as CI does (Linux, no webcam or controller needed):

```
sudo apt-get install -y libevdev2 python3-tk
pip install -r requirements-ci.txt
pytest
pytest tests/test_gesture_control.py -k joystick    # a subset
ruff check .
```

The app itself can't run on Linux or in CI. Tests fake the webcam, gamepad and
window but use the real model, so say in the PR when a change still needs a try
on a real Windows machine.

## Conventions

- Add new imports to `imports.py`; the other files do `from imports import *`.
- Internal methods start with `__`. Tests reach them as `_ClassName__method`.
- Both panels run a daemon thread. Pass data between them through `input_queue`.
- Gesture names must match the model's exactly (`Thumb_Up`, not `Thumbs_Up`).
- A new or changed gesture, button or image needs a test in `tests/`.
- Dependencies are pinned in `requirements.txt`. `requirements-ci.txt` takes its
  versions from there, so only change app versions in `requirements.txt`.
- `mediapipe` must stay at a version that has `mp.solutions` and accepts the
  pinned `numpy`.

## Workflow

- Work on a branch and open a PR. Never push to `main`.
- Never merge a PR, turn on auto-merge, or approve one. Only the owner does that,
  even if your token would allow it.
- Never skip, delete or loosen a test to make CI pass.

## Off-limits unless the owner asks for it

- `tasks/gesture_recognizer.task`: the trained model, a binary
- `assets/`: images whose sizes match the positions in `gamepad_assets.py`
- `.github/`: CI, code owners and the rules protecting `main`
- Upgrading dependencies as a side effect of other work
