"""Native folder-picker dialog, so the batch folder is chosen from an
Explorer/Finder window instead of typed in by hand.

Runs on the same machine as the browser (the app binds to localhost), so a
native OS dialog spawned from the server is effectively a client-side picker.
"""

from __future__ import annotations

import subprocess

from . import config

PROMPT = "Choose a folder to transcribe"


class DialogError(RuntimeError):
    pass


def pick_folder() -> str | None:
    """Block until the user picks a folder or cancels. Returns the chosen
    absolute path, or None if cancelled."""
    if config.IS_WINDOWS:
        return _pick_folder_windows()
    if config.IS_MAC:
        return _pick_folder_mac()
    raise DialogError(
        "The folder picker needs Windows or macOS. Paste the path into the "
        "CLI instead: transcribeme batch <folder>"
    )


def _pick_folder_windows() -> str | None:
    script = (
        "Add-Type -AssemblyName System.Windows.Forms | Out-Null; "
        "$dialog = New-Object System.Windows.Forms.FolderBrowserDialog; "
        f"$dialog.Description = '{PROMPT}'; "
        "$dialog.ShowNewFolderButton = $false; "
        # A hidden PowerShell has no window of its own, so an ownerless dialog
        # opens behind the browser and the request appears to hang. Give it an
        # invisible, always-on-top owner so it comes to the front.
        "$owner = New-Object System.Windows.Forms.Form; "
        "$owner.TopMost = $true; $owner.ShowInTaskbar = $false; "
        "$owner.StartPosition = 'CenterScreen'; $owner.Size = '1,1'; "
        "$owner.Opacity = 0; $owner.Show(); $owner.Activate(); "
        "try { "
        "if ($dialog.ShowDialog($owner) -eq [System.Windows.Forms.DialogResult]::OK) { "
        "[Console]::Out.Write($dialog.SelectedPath) "
        "} "
        "} finally { $owner.Close(); $owner.Dispose() }"
    )
    result = subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-STA",
         "-WindowStyle", "Hidden", "-Command", script],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if result.returncode != 0:
        raise DialogError(result.stderr.strip() or "Could not open the folder picker.")
    return result.stdout.strip() or None


def _pick_folder_mac() -> str | None:
    script = f'POSIX path of (choose folder with prompt "{PROMPT}")'
    result = subprocess.run(
        ["osascript", "-e", script],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if result.returncode != 0:
        if "-128" in result.stderr:  # user cancelled
            return None
        raise DialogError(result.stderr.strip() or "Could not open the folder picker.")
    return result.stdout.strip() or None
