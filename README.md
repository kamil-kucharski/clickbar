# ClickBar

A lightweight Windows autoclicker with a compact floating toolbar, configurable
click rate, and global keyboard shortcuts.

![ClickBar floating toolbar](image/screenshot.png)

## Download

Download `ClickBar.exe` from the
[latest GitHub Release](https://github.com/kamil-kucharski/clickbar/releases/latest).

## Features

- Adjustable click rate from 1 to 100 CPS
- Global F7, F8, and F9 keyboard shortcuts
- Compact, draggable, always-on-top toolbar
- System tray controls
- Saved CPS and toolbar position

## Usage

1. Move the cursor to the desired position and press **F7**.
2. Set the preferred CPS value.
3. Press **F8** to start or stop clicking.
4. Press **F9** to hide or show the toolbar.

| Key | Action |
| --- | --- |
| F7 | Select click position |
| F8 | Start / Stop |
| F9 | Hide / Show |

## Important

- While active, ClickBar keeps the physical cursor at the selected position.
- The mouse cannot be used elsewhere until clicking is stopped.
- ClickBar performs regular mouse clicks and does not click inactive windows in
  the background.
- Windows may block input into applications running with higher privileges.

## Build from source

Requires Windows 10/11 and Python 3.12 or newer.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install pyinstaller
pyinstaller --noconfirm --clean --onefile --windowed --name ClickBar --icon image/app_icon.ico --add-data "image/app_icon.ico;image" --hidden-import pynput.keyboard._win32 --hidden-import pynput.mouse._win32 main.py
```

The executable will be created as `dist/ClickBar.exe`.
