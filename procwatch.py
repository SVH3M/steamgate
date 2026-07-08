"""Process watching, killing, and launching for the gated apps (Windows)."""

import os
import subprocess

CREATE_NO_WINDOW = 0x08000000


def exe_name(path):
    return os.path.basename(path).lower()


def running_exes(exe_names):
    """Return the subset of exe_names currently running."""
    out = subprocess.run(
        ["tasklist", "/FO", "CSV", "/NH"],
        capture_output=True, text=True, creationflags=CREATE_NO_WINDOW,
    ).stdout.lower()
    return [e for e in exe_names if f'"{e.lower()}"' in out]


def kill(exe):
    subprocess.run(["taskkill", "/F", "/T", "/IM", exe],
                   capture_output=True, creationflags=CREATE_NO_WINDOW)
    # Steam's browser helper occasionally survives the tree kill
    if exe.lower() == "steam.exe":
        subprocess.run(["taskkill", "/F", "/T", "/IM", "steamwebhelper.exe"],
                       capture_output=True, creationflags=CREATE_NO_WINDOW)


def launch(path):
    try:
        subprocess.Popen([path], cwd=os.path.dirname(path) or None,
                         creationflags=CREATE_NO_WINDOW)
        return True
    except Exception:
        return False


def set_startup(enable, target):
    """Add/remove a shortcut in the user's Startup folder.

    `target` is either the packaged .exe or main.py (run via pythonw).
    """
    if enable:
        if target.lower().endswith(".py"):
            exe, args = "pythonw.exe", f'"{target}"'
        else:
            exe, args = target, ""
        ps = (
            "$s=(New-Object -ComObject WScript.Shell).CreateShortcut("
            "[Environment]::GetFolderPath('Startup')+'\\SteamGate.lnk');"
            f"$s.TargetPath='{exe}';"
            f"$s.Arguments='{args}';"
            f"$s.WorkingDirectory='{os.path.dirname(target)}';"
            "$s.Save()"
        )
    else:
        ps = ("Remove-Item ([Environment]::GetFolderPath('Startup')"
              "+'\\SteamGate.lnk') -ErrorAction SilentlyContinue")
    subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                   capture_output=True, creationflags=CREATE_NO_WINDOW)
