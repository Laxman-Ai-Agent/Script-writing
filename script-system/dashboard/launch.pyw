"""Desktop launcher: starts server.py in the background if it is not running, then opens Script Studio
in its own Edge app window (no browser tabs or address bar). The desktop shortcut runs: pythonw launch.pyw"""
import socket, subprocess, sys, time, webbrowser
from pathlib import Path

HERE = Path(__file__).parent
URL = "http://localhost:8765"
EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")


def up():
    with socket.socket() as s:
        s.settimeout(0.3)
        return s.connect_ex(("127.0.0.1", 8765)) == 0


if not up():
    log = open(HERE / "server.log", "a", encoding="utf-8")
    subprocess.Popen([sys.executable, "-X", "utf8", str(HERE / "server.py")], cwd=HERE, stdout=log, stderr=log,
                     creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    for _ in range(50):  # up to ~10 s
        if up():
            break
        time.sleep(0.2)

if EDGE.exists():
    subprocess.Popen([str(EDGE), f"--app={URL}", "--window-size=1400,900"])
else:
    webbrowser.open(URL)
