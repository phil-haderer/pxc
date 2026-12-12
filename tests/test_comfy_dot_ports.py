# tags: comfy, window
"""The ComfyUI dot without a connection every second (way E, user 12.12.; a user saw the new connections with their rising
source ports as a port scan). On this computer the dot reads the system's list of listening ports (portowner.listen_key):
nothing listens = red at once, a new program on the port is asked once for real, the same one again only every
COMFY_CHECK_S; another computer, or a list that cannot see ComfyUI, is asked every COMFY_ASK_S (5 s). Real questions go to
/queue on a fresh connection. Runs against the stubbed Tk of test_gui_presets, never against port 8188.

    python tests/test_comfy_dot_ports.py
"""
import http.server
import json
import os
import queue
import socket
import sys
import tempfile
import threading
import time
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_settings_ui as ts  # noqa: E402  (installs the Tk stub and a temporary PCCOMFY_HOME)

from pccomfy import comfyaddr, gui_state, portowner  # noqa: E402

OK, BAD = "ConnOk.TLabel", "ConnBad.TLabel"


def check_portowner():
    v4 = [(8188, 100), (135, 4)]
    v6 = [(8188, 100), (445, 4)]
    table = lambda fam: v4 if fam == socket.AF_INET else v6           # noqa: E731
    assert portowner.listen_key(8188, windows_table=table) == frozenset({"pid:100"})
    assert portowner.listen_key(9999, windows_table=table) == frozenset()
    only6 = lambda fam: None if fam == socket.AF_INET else [(8188, 7)]  # noqa: E731  (ComfyUI with --listen ::)
    assert portowner.listen_key(8188, windows_table=only6) == frozenset({"pid:7"})
    assert portowner.listen_key(8188, windows_table=lambda fam: None) is None    # no table at all: cannot tell, never "nobody"
    # Linux: /proc/net/tcp and tcp6, a listening line (state 0A) on 8188 = 0x1FFC
    with tempfile.TemporaryDirectory() as d:
        assert portowner._linux_listen_inodes(8188, d) is None                    # neither table readable
        (Path(d) / "net").mkdir()
        head = "  sl  local_address rem_address   st tx_queue rx_queue tr tm->when retrnsmt   uid  timeout inode\n"
        (Path(d) / "net" / "tcp").write_text(
            head + "   0: 0100007F:1FFC 00000000:0000 0A 00000000:00000000 00:00000000 00000000  1000        0 12345 1\n"
                   "   1: 0100007F:1FFC 0100007F:C350 01 00000000:00000000 00:00000000 00000000  1000        0 999 1\n")
        assert portowner._linux_listen_inodes(8188, d) == {"12345"}               # the connected line (01) does not count
        assert portowner._linux_listen_inodes(8189, d) == set()
    # the real table of this computer: a socket that listens is seen, closed it is gone
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    s.listen()
    port = s.getsockname()[1]
    seen = portowner.listen_key(port)
    s.close()
    if sys.platform == "darwin":
        assert seen is None
    else:
        assert seen, seen
        assert portowner.listen_key(port) == frozenset()
    assert comfyaddr.listen_key("http://192.168.1.20:8188") is None              # another computer: the list cannot tell


class QueueHandler(http.server.BaseHTTPRequestHandler):
    answer = {"queue_running": [], "queue_pending": []}
    paths: list = []

    def do_GET(self):
        QueueHandler.paths.append(self.path)
        body = json.dumps(QueueHandler.answer).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


def check_queue_probe():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), QueueHandler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        ok, _m, refused = comfyaddr.probe_ex(url, 2.0, path="/queue")
        assert ok and not refused and QueueHandler.paths == ["/queue"], QueueHandler.paths
        QueueHandler.answer = {"hello": 1}                                       # another program on the port
        ok, msg, refused = comfyaddr.probe_ex(url, 2.0, path="/queue")
        assert not ok and not refused and "Not ComfyUI" in msg, msg
    finally:
        srv.shutdown()
        srv.server_close()


def check_watcher():
    app = ts.make_app()
    app.refresh = lambda: None
    app.events = queue.Queue()
    app.root.after = lambda *a, **k: None
    clock = [1000.0]
    keys = {"now": frozenset({"pid:1"})}
    asked = []
    answer = {"ok": True}
    old_time, old_probe, old_key = gui_state.time, comfyaddr.probe_ex, comfyaddr.listen_key
    gui_state.time = types.SimpleNamespace(monotonic=lambda: clock[0])
    comfyaddr.probe_ex = lambda url, timeout=3.0, path="/system_stats": (asked.append((clock[0], path)),
                                                                          (answer["ok"], "", False))[1]
    comfyaddr.listen_key = lambda url: keys["now"]
    env = os.environ.pop("PCCOMFY_NO_WATCH", None)

    def look(dt=1.0):
        clock[0] += dt
        app._watch_comfy()
        for _ in range(300):                       # the real question runs in a thread
            if not getattr(app, "_watching", False):
                break
            time.sleep(0.01)
        while not app.events.empty():
            kind, data = app.events.get()
            assert kind == "alive"
            app._comfy_alive(*data)

    def green():
        return app.lbl_dot.cget("style") == OK

    try:
        app._comfy_up, app._comfy_read = True, True
        look(0)
        assert [p for _t, p in asked] == ["/queue"], asked                          # first look: asked once
        app._apply_refresh({"comfy": True})
        assert green()
        for _ in range(58):                                                       # the same program: no question for a minute
            look()
        assert len(asked) == 1, asked
        look(2)
        assert len(asked) == 2, asked                                             # COMFY_CHECK_S later: asked again
        # ComfyUI closed: nothing listens, red at once, without a question
        keys["now"] = frozenset()
        look()
        assert app.lbl_dot.cget("style") == BAD and len(asked) == 2
        look()
        assert len(asked) == 2
        # started again: a new program on the port is asked at once
        keys["now"] = frozenset({"pid:2"})
        look()
        assert len(asked) == 3
        app._apply_refresh({"comfy": True})
        assert green()
        # restarted between two looks (another pid): read anew once it answers
        keys["now"] = frozenset({"pid:3"})
        look()
        assert len(asked) == 4 and app._comfy_read is None, app._comfy_read
        app._apply_refresh({"comfy": True})
        # listens but does not answer (hangs): every COMFY_ASK_S, red after the misses
        answer["ok"] = False
        look(61)
        n = len(asked)
        assert green()                                                            # one miss: still green (a model loading)
        look(1)
        assert len(asked) == n                                                    # after a miss: every COMFY_ASK_S, not every second
        look(4)
        assert len(asked) == n + 1 and green()
        look(5)
        assert len(asked) == n + 2 and app.lbl_dot.cget("style") == BAD           # COMFY_FAILS_RED misses: red within ~11 s
        # during a run: no question, and nothing listening never turns the dot red (the WebSocket reports)
        answer["ok"] = True
        app._comfy_up, app._comfy_read, app._comfy_fails = True, True, 0
        app._apply_refresh({"comfy": True})
        app._running = True
        keys["now"] = frozenset()
        n = len(asked)
        look(120)
        assert green() and len(asked) == n
        app._running = False
        look()
        assert app.lbl_dot.cget("style") == BAD
        # another computer (no list): asked every COMFY_ASK_S, not every second
        keys["now"] = None
        app._comfy_look_url = None
        asked.clear()
        look()
        look(1)
        look(1)
        assert len(asked) == 1, asked
        look(3)
        assert len(asked) == 2, asked
        # the list cannot see a ComfyUI that answers (WSL, Docker): asked, then the list is off for this address
        keys["now"] = frozenset()
        app._comfy_look_url = None
        app._comfy_up = True
        asked.clear()
        look()
        assert len(asked) == 1 and app._comfy_table_off and green() is not None
        calls = []
        comfyaddr.listen_key = lambda url: calls.append(url) or frozenset()
        look(1)
        look(5)
        assert calls == [] and len(asked) == 2, (calls, asked)                     # no list any more, every 5 s
    finally:
        gui_state.time, comfyaddr.probe_ex, comfyaddr.listen_key = old_time, old_probe, old_key
        if env is not None:
            os.environ["PCCOMFY_NO_WATCH"] = env
    assert gui_state.COMFY_ASK_S == 5.0 and gui_state.COMFY_CHECK_S == 60.0 and gui_state.COMFY_WATCH_MS == 1000


def main():
    check_portowner()
    check_queue_probe()
    check_watcher()
    print("ok")


if __name__ == "__main__":
    main()
