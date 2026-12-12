# tags: release, photocraft
"""Desktop shortcut (user 28.10., option B): "PxC" starts PhotoCraft with the control channel like the starter
.bat, then the PxC window, without a console window. The shortcut itself is made in a temporary folder here, never
on the desktop.

    python tests/test_launcher.py
"""
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from pccomfy import launcher  # noqa: E402

EXE = r"C:\apps\photocraft-0.17.0-windows-x64-portable\photocraft.exe"


def cfg(tmp):
    return {"photocraft": {"host": "127.0.0.1", "port": 7878, "token_file": str(tmp / "photocraft.token"),
                           "exchange_dir": str(tmp / "exchange")}}


def args_checks():
    tmp = Path(tempfile.mkdtemp())
    args = launcher.photocraft_args(EXE, cfg(tmp))
    assert args == [EXE, "--control", "7878", "--control-token-file", str(tmp / "photocraft.token"),
                    "--automation-read-root", str(tmp / "exchange"), "--automation-write-root", str(tmp / "exchange")]
    # the same flags as the starter .bat (that file is only in the private working repo, not in a release)
    bat_file = ROOT / "test new user.bat"
    if bat_file.exists():
        bat = bat_file.read_text(encoding="utf-8", errors="replace")
        for flag in args[1::2]:
            assert flag in bat, flag


def tilde_checks():
    """Linux (found in the VM 4.11.): the exchange folder is "~/.cache/pccomfy/exchange"; PhotoCraft gets the real path, and no
    folder named "~" appears in the working directory."""
    home = Path(tempfile.mkdtemp())
    old = os.environ.get("HOME"), os.environ.get("USERPROFILE")
    os.environ["HOME"] = os.environ["USERPROFILE"] = str(home)
    try:
        c = {"photocraft": {"host": "127.0.0.1", "port": 7878, "token_file": "~/.config/pccomfy/photocraft.token",
                            "exchange_dir": "~/.cache/pccomfy/exchange"}}
        args = launcher.photocraft_args(EXE, c)
        want = str(home / ".cache" / "pccomfy" / "exchange")
        assert args[args.index("--automation-read-root") + 1] == want and args[args.index("--automation-write-root") + 1] == want
        assert args[args.index("--control-token-file") + 1] == str(home / ".config" / "pccomfy" / "photocraft.token")
        assert not any(a.startswith("~") for a in args)                          # inside a path "~" is fine: FDK-DE~1 on Windows
        exe = home / "photocraft"
        exe.write_bytes(b"")
        launcher.start_photocraft(str(exe), c, is_open=lambda: True)             # running already: nothing is made
        launcher.start_photocraft(str(exe), c, is_open=iter([False, True]).__next__, popen=lambda *a, **k: None, sleep=lambda s: None)
        assert (home / ".cache" / "pccomfy" / "exchange").is_dir() and not (ROOT / "~").exists()
    finally:
        for k, v in zip(("HOME", "USERPROFILE"), old):
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def start_checks():
    tmp = Path(tempfile.mkdtemp())
    exe = tmp / "photocraft.exe"
    exe.write_bytes(b"")
    c = cfg(tmp)
    started = []
    # running with the control channel already: nothing is started
    assert launcher.start_photocraft(str(exe), c, is_open=lambda: True, popen=lambda *a, **k: started.append(a)) is False
    assert started == []
    # not running: started once, then the port opens
    state = {"open": False, "polls": 0}

    def is_open():
        state["polls"] += 1
        return state["open"]

    def popen(args, **kw):
        started.append(args)
        state["open"] = True
    assert launcher.start_photocraft(str(exe), c, is_open=is_open, popen=popen, sleep=lambda s: None) is True
    assert started == [launcher.photocraft_args(str(exe), c)] and (tmp / "exchange").is_dir()
    # the port never opens: a clear message
    try:
        launcher.start_photocraft(str(exe), c, is_open=lambda: False, popen=lambda *a, **k: None, sleep=lambda s: None, wait_s=0.05)
        raise AssertionError("no error")
    except launcher.LaunchError as e:
        assert "7878" in str(e)
    # no PhotoCraft at that path
    try:
        launcher.start_photocraft(str(tmp / "missing.exe"), c, is_open=lambda: False)
        raise AssertionError("no error")
    except launcher.LaunchError as e:
        assert "not found" in str(e)


def shortcut_checks():
    spec = launcher.shortcut_spec(EXE)
    assert spec["name"] == "PxC" and spec["icon"] == EXE + ",0"
    assert str(launcher.SCRIPT) in spec["args"] and f'--photocraft "{EXE}"' in spec["args"] and launcher.SCRIPT.exists()
    if sys.platform != "win32":
        return
    assert spec["target"].lower().endswith("pythonw.exe")             # no console window
    folder = tempfile.mkdtemp()
    lnk = launcher.create_shortcut(EXE, folder=folder)
    assert lnk == Path(folder) / "PxC.lnk" and lnk.exists()
    # the shortcut of older versions is removed (exactly that file), other files stay
    assert launcher.LEGACY_SHORTCUT == "PhotoCraft AI.lnk"
    folder2 = tempfile.mkdtemp()
    (Path(folder2) / launcher.LEGACY_SHORTCUT).write_text("old", encoding="utf-8")
    (Path(folder2) / "Other.lnk").write_text("keep", encoding="utf-8")
    launcher.create_shortcut(EXE, folder=folder2)
    assert (Path(folder2) / "PxC.lnk").exists() and not (Path(folder2) / launcher.LEGACY_SHORTCUT).exists()
    assert (Path(folder2) / "Other.lnk").exists()
    ps = (f"[Console]::OutputEncoding = [Text.Encoding]::UTF8; $s = (New-Object -ComObject WScript.Shell).CreateShortcut('{lnk}'); "
          "$s.TargetPath; $s.Arguments; $s.IconLocation; $s.WorkingDirectory")
    out = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, encoding="utf-8",
                         timeout=60).stdout
    target, args, icon, workdir = out.strip().splitlines()
    assert target.lower() == spec["target"].lower() and args == spec["args"], (target, args)
    assert re.sub(r",\s*0$", "", icon).lower() == EXE.lower() and workdir.lower() == str(launcher.ROOT).lower()


def cli_checks():
    from pccomfy import __main__ as cli
    called = []
    old = launcher.main_shortcut
    launcher.main_shortcut = lambda exe, name: called.append((exe, name)) or 0
    try:
        assert cli.main(["shortcut", "--photocraft", EXE]) == 0
    finally:
        launcher.main_shortcut = old
    assert called == [(EXE, "PxC")]


def find_checks():
    tmp = Path(tempfile.mkdtemp())
    assert launcher.find_photocraft([tmp]) is None
    for name in ("photocraft-0.16.0-windows-x64-portable", "photocraft-0.17.0-windows-x64-portable", "photocraft-comfyui-bridge"):
        (tmp / name).mkdir()
    for name in ("photocraft-0.16.0-windows-x64-portable", "photocraft-0.17.0-windows-x64-portable"):
        (tmp / name / launcher.exe_name()).write_bytes(b"")
        (tmp / name / launcher.exe_name()).chmod(0o755)
    (tmp / "photocraft-0.99.0-nothing-here").mkdir()          # no exe inside: ignored
    assert launcher.find_photocraft([tmp / "missing", tmp]) == str(tmp / "photocraft-0.17.0-windows-x64-portable" / launcher.exe_name())
    # no --photocraft: found, then used (the .lnk itself is not made here)
    made = []
    old = launcher.create_shortcut, launcher.find_photocraft, launcher.ask_photocraft
    launcher.find_photocraft = lambda: EXE
    launcher.create_shortcut = lambda exe, name=launcher.NAME, folder=None: made.append(exe) or Path("x.lnk")
    try:
        if sys.platform == "win32":
            assert launcher.main_shortcut(None) in (0, 1) and (made == [EXE] or not Path(EXE).exists())
        launcher.find_photocraft, launcher.ask_photocraft = (lambda: None), (lambda: None)
        assert launcher.main_shortcut(None) == 1               # nothing found, nothing chosen: a message, no crash
    finally:
        launcher.create_shortcut, launcher.find_photocraft, launcher.ask_photocraft = old


def linux_find_checks():
    """The Linux search runs on every system (os.access finds a file executable on Windows)."""
    tmp = Path(tempfile.mkdtemp())
    assert launcher._find_photocraft_linux([tmp]) is None
    for name in ("photocraft-0.18.0-linux-x64", "photocraft-0.19.0-linux-x64"):
        (tmp / name).mkdir()
        (tmp / name / "photocraft").write_bytes(b"")
        (tmp / name / "photocraft").chmod(0o755)
    (tmp / "photocraft-0.99.0-not-executable").mkdir()
    (tmp / "photocraft-0.99.0-not-executable" / "photocraft").write_bytes(b"")
    (tmp / "photocraft-0.99.0-not-executable" / "photocraft").chmod(0o644)
    (tmp / "photocraft-comfyui-bridge").mkdir()                  # this plugin's own folder: no binary inside
    found = launcher._find_photocraft_linux([tmp / "missing", tmp])
    assert found in (str(tmp / "photocraft-0.19.0-linux-x64" / "photocraft"),
                     str(tmp / "photocraft-0.99.0-not-executable" / "photocraft")), found
    if sys.platform != "win32":                                   # Windows treats every file as executable
        assert found == str(tmp / "photocraft-0.19.0-linux-x64" / "photocraft")
    # without roots (what main_shortcut and launch use) $PHOTOCRAFT and PATH count: find_photocraft must not skip them on Linux
    fake = tmp / "my-photocraft"
    fake.write_bytes(b"")
    old_env = os.environ.get("PHOTOCRAFT")
    os.environ["PHOTOCRAFT"] = str(fake)
    try:
        assert launcher._find_photocraft_linux() == str(fake)
        if sys.platform != "win32":
            assert launcher.find_photocraft() == str(fake)
    finally:
        if old_env is None:
            del os.environ["PHOTOCRAFT"]
        else:
            os.environ["PHOTOCRAFT"] = old_env
    tmp2 = Path(tempfile.mkdtemp())
    app =tmp2 / "PhotoCraft-0.20.0-x86_64.AppImage"
    app.write_bytes(b"")
    app.chmod(0o755)
    assert launcher._find_photocraft_linux([tmp2]) == str(app)
    # the binary itself as a plain file (e.g. ~/.local/bin/photocraft, not in PATH on Arch; install matrix 8.11.)
    tmp3 = Path(tempfile.mkdtemp())
    plain = tmp3 / "photocraft"
    plain.write_bytes(b"")
    plain.chmod(0o755)
    assert launcher._find_photocraft_linux([tmp3]) == str(plain)
    (tmp3 / "photocraft.txt").write_bytes(b"")                    # another file with the name in it is not PhotoCraft
    assert launcher._find_photocraft_linux([tmp3]) == str(plain)
    assert launcher._find_photocraft_linux([tmp3, tmp2]) == str(app)   # a copy with a version in its name wins
    if sys.platform != "win32":
        plain.chmod(0o644)
        assert launcher._find_photocraft_linux([tmp3]) is None    # not executable: not PhotoCraft


def flatpak_checks():
    """PhotoCraft as a Flatpak (tester report 5.11.): `flatpak:<id>` becomes `flatpak run --filesystem=... <id> --control ...`;
    the sandbox sees only Pictures/Documents, so the token and exchange folders are opened for the run."""
    tmp = Path(tempfile.mkdtemp())
    c = cfg(tmp)
    exe = "flatpak:ai.storyteller.photocraft"
    args = launcher.photocraft_args(exe, c)
    assert args[:5] == ["flatpak", "run", f"--filesystem={tmp}", f"--filesystem={tmp / 'exchange'}", "ai.storyteller.photocraft"], args
    assert args[5:] == launcher.photocraft_args("/x/photocraft", c)[1:]               # the rest is the same as for a binary
    assert launcher.photocraft_args("/x/photocraft", c)[0] == "/x/photocraft"       # a binary is unchanged
    started = []
    state = {"open": False}
    assert launcher.start_photocraft(exe, c, is_open=lambda: state["open"], sleep=lambda s: None,
                                     popen=lambda a, **k: (started.append(a), state.update(open=True))) is True
    assert started == [args] and (tmp / "exchange").is_dir()
    # detection: `flatpak info` ok -> flatpak:<id>; not installed, failing or no flatpak -> None
    class Done:
        def __init__(self, rc): self.returncode = rc
    assert launcher._find_flatpak(run=lambda *a, **k: Done(0), which=lambda n: "/usr/bin/flatpak") == (
        None if launcher.IS_WINDOWS else exe)
    assert launcher._find_flatpak(run=lambda *a, **k: Done(1), which=lambda n: "/usr/bin/flatpak") is None
    assert launcher._find_flatpak(run=lambda *a, **k: Done(0), which=lambda n: None) is None
    def boom(*a, **k): raise OSError("x")
    assert launcher._find_flatpak(run=boom, which=lambda n: "/usr/bin/flatpak") is None
    assert launcher.is_flatpak(exe) and not launcher.is_flatpak("/x/flatpak") and not launcher.is_flatpak("")
    # a shortcut for it is accepted (nothing to look up on disk)
    folder = tempfile.mkdtemp()
    assert "flatpak" not in launcher.create_desktop_entry(exe, folder=folder).read_text(encoding="utf-8")   # B2: path remembered


def desktop_checks():
    # quoting: spaces stay in one argument; " ` $ \ are escaped and backslashes doubled; % is doubled
    assert launcher._desktop_arg("/a b/c") == '"/a b/c"'
    assert launcher._desktop_arg('x"y') == '"x\\\\"y"'
    assert launcher._desktop_arg("50%") == '"50%%"'
    assert launcher._desktop_arg("a$b") == '"a\\\\$b"'
    text = launcher.desktop_entry("/opt/photo craft/photocraft", python="/home/u/my app/.venv/bin/python")
    lines = dict(l.split("=", 1) for l in text.splitlines() if "=" in l)
    assert text.startswith("[Desktop Entry]\n") and text.endswith("\n")
    assert lines["Type"] == "Application" and lines["Name"] == "PxC" and lines["Terminal"] == "false"
    assert lines["StartupWMClass"] == "pccomfy" and lines["Path"] == str(launcher.ROOT)
    assert lines["Exec"].startswith('"/home/u/my app/.venv/bin/python" ') and lines["Exec"].endswith('pxc.pyw"')
    # B2/B3 (laptop test 11.12.): no PhotoCraft path in Exec=, else PhotoCraft's AppRun skips and later deletes its own entry
    assert "--photocraft" not in text and "photo craft" not in text
    folder = tempfile.mkdtemp()
    path = launcher.create_desktop_entry("/x/photocraft", folder=folder)
    assert path == Path(folder) / "pxc.desktop" and "Exec=" in path.read_text(encoding="utf-8")
    # the menu entry of older versions is removed (exactly that file), other files stay
    assert launcher.LEGACY_DESKTOP == "photocraft-ai.desktop"
    folder = tempfile.mkdtemp()
    (Path(folder) / launcher.LEGACY_DESKTOP).write_text("old", encoding="utf-8")
    (Path(folder) / "other.desktop").write_text("keep", encoding="utf-8")
    path = launcher.create_desktop_entry("/x/photocraft", folder=folder)
    assert path.exists() and not (Path(folder) / launcher.LEGACY_DESKTOP).exists()
    assert (Path(folder) / "other.desktop").read_text(encoding="utf-8") == "keep"


def launch_checks():
    tmp = Path(tempfile.mkdtemp())
    c = cfg(tmp)
    # no path at all: a clear message instead of starting "" (Path("") exists: it is the current folder)
    try:
        launcher.start_photocraft("", c, is_open=lambda: False)
        raise AssertionError("no error")
    except launcher.LaunchError as e:
        assert "--photocraft" in str(e)
    # Linux starts PhotoCraft in its own session; Windows gets exactly the arguments it always got
    exe = tmp / launcher.exe_name()
    exe.write_bytes(b"")
    seen = []
    state = {"open": False}
    launcher.start_photocraft(str(exe), c, is_open=lambda: state["open"],
                              popen=lambda args, **kw: (seen.append(kw), state.update(open=True)), sleep=lambda s: None)
    expected = {"cwd": str(launcher.photocraft_cwd()), "close_fds": True}      # the Pictures folder, not ROOT (26.11.)
    if sys.platform != "win32":
        expected["start_new_session"] = True
    assert seen == [expected], seen
    assert launcher.photocraft_cwd() != launcher.ROOT and launcher.photocraft_cwd().is_dir()
    from pccomfy import hostos
    assert hostos.pictures_dir().is_absolute()
    if sys.platform == "win32":
        assert hostos._windows_downloads() == hostos._windows_known_folder(hostos.FOLDERID_DOWNLOADS)
    real = hostos.pictures_dir
    try:
        hostos.pictures_dir = lambda: tmp / "no-such-folder"
        assert launcher.photocraft_cwd() == Path.home(), "a missing Pictures folder: home"
        hostos.pictures_dir = lambda: tmp
        assert launcher.photocraft_cwd() == tmp
    finally:
        hostos.pictures_dir = real


def appimage_checks():
    """PhotoCraft as an AppImage (issue pxc #8): the file dialog lets an AppImage be chosen on Linux, the home folder and
    ~/AppImages are searched, an AppImage without the execute bit gives a chmod hint, the chosen path is remembered and
    found first after $PHOTOCRAFT, and without a window the path can be typed in the terminal."""
    real_win = launcher.IS_WINDOWS
    try:
        launcher.IS_WINDOWS = False
        types = launcher.photocraft_filetypes()
        assert ("All files", "*") in types, types
        # user report 11.12.: Tk's Linux dialog (tkfbox.tcl) takes the first pattern matching {^\*\.\w+$} as a default
        # extension and appends it to a chosen name without one: the .deb's /usr/bin/photocraft became
        # "/usr/bin/photocraft.AppImage" does not exist. No such pattern may be in the filter.
        pats = types[0][1].split()
        assert not [p for p in pats if re.match(r"^\*\.\w+$", p)], pats
        import tkinter
        tcl = tkinter.Tcl()
        shown = lambda name: any(tcl.eval(f"string match {{{p}}} {{{name}}}") == "1" for p in pats)
        for name in ("photocraft", "photocraft-0.24.6-linux-x86_64.AppImage", "PhotoCraft.appimage", "Photocraft-x.AppImage"):
            assert shown(name), name
        assert not shown("gimp") and not shown("notes.txt")
        launcher.IS_WINDOWS = True
        assert launcher.photocraft_filetypes() == [("PhotoCraft", "photocraft.exe")]       # Windows unchanged
        assert launcher._ask_in_terminal(read=lambda q: "x", tty=True) is None
        launcher.IS_WINDOWS = False
        assert launcher._ask_in_terminal(read=lambda q: '  "~/Apps/PhotoCraft.AppImage" ', tty=True) ==             str(Path("~/Apps/PhotoCraft.AppImage").expanduser())
        assert launcher._ask_in_terminal(read=lambda q: "", tty=True) is None
        assert launcher._ask_in_terminal(read=lambda q: "/x", tty=False) is None           # no terminal: no question
    finally:
        launcher.IS_WINDOWS = real_win
    roots = launcher.linux_roots()
    assert Path.home() in roots and Path.home() / "AppImages" in roots and Path.home() / "Applications" in roots
    # the remembered path wins over the search, a missing file does not count
    tmp = Path(tempfile.mkdtemp())
    app = tmp / "photocraft.AppImage"
    app.write_bytes(b"")
    app.chmod(0o755)
    old_env, real_get = os.environ.pop("PHOTOCRAFT", None), launcher.cfgmod.get_setting
    try:
        launcher.cfgmod.get_setting = lambda k, d=None: str(app) if k == launcher.LINUX_PATH_KEY else d
        assert launcher._find_photocraft_linux() == str(app)
        launcher.cfgmod.get_setting = lambda k, d=None: str(tmp / "gone.AppImage") if k == launcher.LINUX_PATH_KEY else d
        assert launcher._find_photocraft_linux() != str(tmp / "gone.AppImage")
    finally:
        launcher.cfgmod.get_setting = real_get
        if old_env is not None:
            os.environ["PHOTOCRAFT"] = old_env
    if sys.platform != "win32":
        app.chmod(0o644)                                  # downloaded, never made executable
        assert launcher._find_photocraft_linux([tmp]) is None
        assert launcher.NOT_EXECUTABLE == [app] and "chmod +x" in launcher.not_executable_hint()
    launcher.NOT_EXECUTABLE.clear()
    assert launcher.not_executable_hint() == ""


class Proc:
    """A started PhotoCraft: poll() is None while it runs, else its exit code."""
    def __init__(self, code=None):
        self.code = code

    def poll(self):
        return self.code


def control_port_checks():
    """User report 11.12. (portable PhotoCraft 0.24.5): "PhotoCraft did not open the control port 7878". A: a port Windows
    reserves (Hyper-V, WSL, Docker) or another program holds is replaced by the next free one, remembered and used;
    a port from config.toml is kept and named. B: a slow PhotoCraft gets longer, one that closed itself is named."""
    tmp = Path(tempfile.mkdtemp())
    exe = tmp / "photocraft.exe"
    exe.write_bytes(b"")
    # A: the configured port is free: nothing changes
    c = cfg(tmp)
    assert launcher.ensure_control_port(c, bindable=lambda h, p: True, remember=lambda p: 1 / 0) == 7878
    # reserved: the next free one, remembered, written into the config the window gets
    kept = []
    c = cfg(tmp)
    assert launcher.ensure_control_port(c, bindable=lambda h, p: p >= 7881, remember=kept.append) == 7881
    assert kept == [7881] and c["photocraft"]["port"] == 7881 and c["photocraft"]["port_source"] == "remembered"
    # the start uses it
    seen = []
    c = cfg(tmp)
    state = {"open": False}
    launcher.start_photocraft(str(exe), c, is_open=lambda: state["open"], sleep=lambda s: None,
                              popen=lambda a, **k: (seen.append(a), state.update(open=True)),
                              bindable=lambda h, p: p != 7878, remember=lambda p: None)
    assert seen and seen[0][seen[0].index("--control") + 1] == "7879", seen
    # a port from config.toml is the user's: a message naming the settings file, never another port
    c = cfg(tmp)
    c["photocraft"]["port_source"] = "file"
    try:
        launcher.ensure_control_port(c, bindable=lambda h, p: False, remember=lambda p: 1 / 0)
        raise AssertionError("no error")
    except launcher.LaunchError as e:
        assert "7878" in str(e) and "config.toml" in str(e) and str(launcher.cfgmod.CONFIG_FILE) in str(e)
    # nothing free at all
    try:
        launcher.ensure_control_port(cfg(tmp), bindable=lambda h, p: False, remember=lambda p: None)
        raise AssertionError("no error")
    except launcher.LaunchError as e:
        assert "No free control port" in str(e)
    assert launcher.free_control_port("127.0.0.1", 65535, lambda h, p: True) is None       # never past 65535
    # the real check: a port this test holds cannot be used, a free one can
    s = __import__("socket").socket()
    try:
        s.bind(("127.0.0.1", 0))
        s.listen(1)
        busy = s.getsockname()[1]
        assert launcher.can_bind("127.0.0.1", busy) is False
    finally:
        s.close()
    assert launcher.can_bind("127.0.0.1", busy) is True
    # config.load: the remembered port is used unless config.toml names one
    from pccomfy import config as cfgmod
    real_get = cfgmod.get_setting
    try:
        cfgmod.get_setting = lambda k, d=None: 7881 if k == cfgmod.CONTROL_PORT_KEY else d
        loaded = cfgmod.load(tmp / "none.toml")                       # an explicit file: settings are not read
        assert loaded["photocraft"]["port"] == 7878 and loaded["photocraft"]["port_source"] == "default"
        real_file = cfgmod.CONFIG_FILE
        cfgmod.CONFIG_FILE = tmp / "config.toml"
        try:
            loaded = cfgmod.load()
            assert loaded["photocraft"]["port"] == 7881 and loaded["photocraft"]["port_source"] == "remembered"
            assert cfgmod.DEFAULTS["photocraft"]["port"] == 7878                                 # a copy, defaults untouched
            (tmp / "config.toml").write_text("[photocraft]\nport = 7900\n", encoding="utf-8")
            loaded = cfgmod.load()
            assert loaded["photocraft"]["port"] == 7900 and loaded["photocraft"]["port_source"] == "file"
            cfgmod.get_setting = lambda k, d=None: True if k == cfgmod.CONTROL_PORT_KEY else d   # junk is ignored
            (tmp / "config.toml").unlink()
            assert cfgmod.load()["photocraft"]["port"] == 7878
        finally:
            cfgmod.CONFIG_FILE = real_file
    finally:
        cfgmod.get_setting = real_get
    # B: PhotoCraft closed itself at once (another copy open): said so, with the exit code and the path
    c = cfg(tmp)
    try:
        launcher.start_photocraft(str(exe), c, is_open=lambda: False, popen=lambda *a, **k: Proc(0), sleep=lambda s: None,
                                  wait_s=0.02, long_s=0.04)
        raise AssertionError("no error")
    except launcher.LaunchError as e:
        assert "closed right after the start" in str(e) and "exit code 0" in str(e) and str(exe) in str(e)
    # still running after wait_s: waits up to long_s, then names the time, the path and the settings file
    polls = {"n": 0}

    def late_open():
        polls["n"] += 1
        return polls["n"] > 4          # the first call is the check before the start

    clock = {"t": 0.0}
    real_mono = launcher.time.monotonic
    launcher.time.monotonic = lambda: clock["t"]
    try:
        assert launcher.start_photocraft(str(exe), c, is_open=late_open, popen=lambda *a, **k: Proc(None),
                                         sleep=lambda s: clock.update(t=clock["t"] + 10), wait_s=20, long_s=60) is True
        assert clock["t"] > 20                                        # it opened after wait_s: the longer wait was used
        clock["t"] = 0.0
        try:
            launcher.start_photocraft(str(exe), c, is_open=lambda: False, popen=lambda *a, **k: Proc(None),
                                      sleep=lambda s: clock.update(t=clock["t"] + 10), wait_s=20, long_s=60)
            raise AssertionError("no error")
        except launcher.LaunchError as e:
            assert "within 60 s" in str(e) and str(exe) in str(e) and "Settings file" in str(e)
    finally:
        launcher.time.monotonic = real_mono
    assert launcher.WAIT_LONG_S > launcher.WAIT_S


def configured_path_checks():
    """C (user report 11.12.): [photocraft] exe in config.toml names PhotoCraft for a start without --photocraft."""
    assert launcher.configured_photocraft({"photocraft": {}}) == ""
    assert launcher.configured_photocraft({"photocraft": {"exe": "  "}}) == ""
    assert launcher.configured_photocraft({"photocraft": {"exe": '"D:/Apps/PC/photocraft.exe"'}}) == str(Path("D:/Apps/PC/photocraft.exe"))
    assert launcher.configured_photocraft({"photocraft": {"exe": "~/pc/photocraft"}}) == str(Path("~/pc/photocraft").expanduser())
    assert launcher.configured_photocraft({"photocraft": {"exe": "flatpak:ai.storyteller.photocraft"}}) == "flatpak:ai.storyteller.photocraft"
    from pccomfy import config as cfgmod
    assert cfgmod.DEFAULTS["photocraft"]["exe"] == ""
    # launch: the configured path is taken before the search
    tmp = Path(tempfile.mkdtemp())
    used = []
    old = launcher.cfgmod.load, launcher.find_photocraft, launcher.start_photocraft, launcher._error
    c = cfg(tmp)
    c["photocraft"]["exe"] = str(tmp / "mine.exe")
    launcher.cfgmod.load = lambda: c
    launcher.find_photocraft = lambda: str(tmp / "found.exe")
    launcher.start_photocraft = lambda exe, cfg: used.append(exe) or (_ for _ in ()).throw(launcher.LaunchError("stop"))
    launcher._error = lambda text: None
    try:
        assert launcher.launch("") == 1 and used == [str(tmp / "mine.exe")]
        used.clear()
        assert launcher.launch(str(tmp / "arg.exe")) == 1 and used == [str(tmp / "arg.exe")]      # --photocraft wins
    finally:
        launcher.cfgmod.load, launcher.find_photocraft, launcher.start_photocraft, launcher._error = old
    # the "not found" message says where to set it
    try:
        launcher.start_photocraft(str(tmp / "missing.exe"), cfg(tmp), is_open=lambda: False)
        raise AssertionError("no error")
    except launcher.LaunchError as e:
        assert "[photocraft] exe" in str(e) and str(tmp / "missing.exe") in str(e)
    example = (ROOT / "config.example.toml").read_text(encoding="utf-8")
    assert "# exe = " in example and r"data\config.toml" in example and "\n# port = 7878" in example


def appimage_first_time_checks():
    """AppImage on the first try (user 11.12.: "appimage muss auf anhieb gehen!", A1–A5 in docs/plan/linux.md):
    the path is read from PhotoCraft's own menu entry, /usr/bin is searched, the execute bit is offered, the AppImage is
    run once with --cli --version and a failure names its cause, the desktop's own file dialog is used, and a moved
    AppImage is found anew with PxC's menu entry rewritten."""
    tmp = Path(tempfile.mkdtemp())
    apps, store = tmp / "applications", tmp / "Software" / "deep"
    apps.mkdir()
    store.mkdir(parents=True)
    app = store / "photocraft-0.24.6-linux-x86_64.AppImage"
    app.write_bytes(b"")
    # A2: PhotoCraft's own entry (written by its AppRun), AppImageLauncher's, a stale one, PxC's own, an unrelated one
    (apps / "ai.storyteller.photocraft.desktop").write_text(
        f'[Desktop Entry]\nType=Application\nName=PhotoCraft\nExec="{app}" %F\n[Desktop Action New]\nExec=/x/photocraft.AppImage\n',
        encoding="utf-8")
    (apps / "appimagekit_ab12-PhotoCraft.desktop").write_text(
        "[Desktop Entry]\nExec=/usr/bin/photocraft.appimage %F\n", encoding="utf-8")                 # the file is gone
    (apps / launcher.DESKTOP_FILE).write_text(f"[Desktop Entry]\nExec=/usr/bin/python3 pxc.pyw --photocraft {app.as_posix()}\n",
                                              encoding="utf-8")
    (apps / "gimp.desktop").write_text("[Desktop Entry]\nExec=/usr/bin/gimp\n", encoding="utf-8")
    assert launcher._exec_path(apps / "ai.storyteller.photocraft.desktop") == app, "Exec of [Desktop Entry], quotes removed"
    assert launcher.from_menu_entries([apps, tmp / "missing"]) == [app], launcher.from_menu_entries([apps])
    roots = launcher.linux_roots()
    assert Path("/usr/bin") in roots and Path("/usr/local/bin") in roots, "an AppImage put into /usr/bin by hand"
    user_dir = launcher.desktop_dirs()[0]
    assert user_dir.name == "applications" and Path("/usr/share/applications") in launcher.desktop_dirs()

    # the search: the menu entry's AppImage comes after PATH, before the folder search; one without execute bit is kept
    real = (launcher.from_menu_entries, launcher.shutil.which, launcher.cfgmod.get_setting, launcher.linux_roots,
            launcher._find_flatpak, os.environ.pop("PHOTOCRAFT", None))
    try:
        launcher.from_menu_entries = lambda dirs=None: [app]
        launcher.shutil.which = lambda name: None
        launcher.cfgmod.get_setting = lambda k, d=None: d
        launcher.linux_roots = lambda: [tmp / "empty"]
        launcher._find_flatpak = lambda: None
        if sys.platform != "win32":
            app.chmod(0o755)
            assert launcher._find_photocraft_linux() == str(app)
            app.chmod(0o644)
            assert launcher._find_photocraft_linux() is None and launcher.NOT_EXECUTABLE == [app]
    finally:
        (launcher.from_menu_entries, launcher.shutil.which, launcher.cfgmod.get_setting, launcher.linux_roots,
         launcher._find_flatpak) = real[:5]
        if real[5] is not None:
            os.environ["PHOTOCRAFT"] = real[5]
    launcher.NOT_EXECUTABLE.clear()

    # A1: the execute bit on his word
    asked = []
    assert launcher.offer_executable(app, ask=lambda q: asked.append(q) or False) is False and "not executable" in asked[0]
    if sys.platform != "win32":
        app.chmod(0o644)
        assert launcher.offer_executable(app, ask=lambda q: True) is True and os.access(app, os.X_OK)
    assert "chmod +x" in launcher.make_executable(tmp / "gone.AppImage")
    assert launcher.yes_in_terminal("x?", read=lambda q: "", tty=True) is True, "Enter = yes"
    assert launcher.yes_in_terminal("x?", read=lambda q: " J ", tty=True) is True
    assert launcher.yes_in_terminal("x?", read=lambda q: "n", tty=True) is False
    assert launcher.yes_in_terminal("x?", read=lambda q: "", tty=False) is None, "no terminal: no answer"

    # A4: one run of the bundled CLI, a hint per cause
    class R:
        def __init__(self, code, out="", err=""):
            self.returncode, self.stdout, self.stderr = code, out, err
    calls = []
    ok = lambda cmd, **kw: calls.append((cmd, kw)) or R(0, "photocraft-cli 0.24.6")
    assert launcher.check_appimage(str(app), run=ok) == ""
    assert calls[0][0] == [str(app), "--cli", "--version"] and calls[0][1]["timeout"] == 60
    assert launcher.check_appimage("/usr/bin/photocraft", run=lambda *a, **k: 1 / 0) == "", "no AppImage: not run"
    fuse = launcher.check_appimage(str(app), run=lambda c, **k: R(127, err="dlopen(): error loading libfuse.so.2"))
    assert "libfuse2t64" in fuse and "fuse-libs" in fuse and "fuse2" in fuse, fuse
    def raise_(e):
        def run(c, **k):
            raise e
        return run
    import errno
    arch = launcher.check_appimage(str(app), run=raise_(OSError(errno.ENOEXEC, "Exec format error")), machine="aarch64")
    assert "aarch64.AppImage" in arch and "another processor" in arch, arch
    assert "noexec" in launcher.check_appimage(str(app), run=raise_(PermissionError(13, "denied")))
    assert launcher.check_appimage(str(app), run=raise_(subprocess.TimeoutExpired("x", 60))) == "", "no answer: not blocked"
    other = launcher.check_appimage(str(app), run=lambda c, **k: R(2, err="something broke"))
    assert "exit code 2" in other and "something broke" in other

    # A3: the desktop's own dialog, kdialog first on KDE, none without a display
    have = lambda tools: (lambda name: f"/usr/bin/{name}" if name in tools else None)
    disp = {"DISPLAY": ":0"}
    z = launcher.native_dialog_cmd(tmp, which=have({"zenity", "kdialog"}), desktop="X-Cinnamon", env=disp)
    assert z[:2] == ["zenity", "--file-selection"] and f"--filename={tmp}/" in z and any("*.AppImage" in a for a in z)
    k = launcher.native_dialog_cmd(tmp, which=have({"zenity", "kdialog"}), desktop="KDE", env={"WAYLAND_DISPLAY": "w"})
    assert k[0] == "kdialog" and "--getopenfilename" in k and str(tmp) in k
    assert launcher.native_dialog_cmd(tmp, which=have({"kdialog"}), desktop="GNOME", env=disp)[0] == "kdialog"
    assert launcher.native_dialog_cmd(tmp, which=have(set()), desktop="", env=disp) is None
    assert launcher.native_dialog_cmd(tmp, which=have({"zenity"}), desktop="", env={}) is None, "no display"
    assert launcher._ask_native(run=lambda c, **k: R(0, f"{app}\n"), cmd=["zenity"]) == (True, str(app))
    assert launcher._ask_native(run=lambda c, **k: R(1), cmd=["zenity"]) == (True, None), "cancelled: no Tk after it"
    assert launcher._ask_native(run=lambda c, **k: R(5), cmd=["zenity"]) == (False, None), "the tool failed: Tk asks"
    assert launcher._ask_native(cmd=[]) == (False, None)

    # B3: an entry of an older PxC loses exactly its --photocraft argument (both forms), the rest stays; never a new one
    entry = apps / launcher.DESKTOP_FILE
    assert launcher.refresh_desktop_entry(folder=str(apps)) is True
    assert entry.read_text(encoding="utf-8") == "[Desktop Entry]\nExec=/usr/bin/python3 pxc.pyw\n"
    assert launcher.refresh_desktop_entry(folder=str(apps)) is False, "nothing left to do: not written again"
    old = " ".join(launcher._desktop_arg(w) for w in ("/h/my app/py", "/h/pxc.pyw", "--photocraft", '/h/a "b" $1 50%.AppImage'))
    entry.write_text(f"[Desktop Entry]\nName=PxC\nExec={old}\nPath=/h\n", encoding="utf-8")
    assert launcher.refresh_desktop_entry(folder=str(apps)) is True
    assert entry.read_text(encoding="utf-8") == '[Desktop Entry]\nName=PxC\nExec="/h/my app/py" "/h/pxc.pyw"\nPath=/h\n'
    fresh = launcher.desktop_entry(str(app), python="/h/py")
    entry.write_text(fresh, encoding="utf-8")
    assert launcher.refresh_desktop_entry(folder=str(apps)) is False and entry.read_text(encoding="utf-8") == fresh
    empty = tmp / "no-entry"
    empty.mkdir()
    assert launcher.refresh_desktop_entry(folder=str(empty)) is False and not list(empty.iterdir())

    # B1: an AppImage in a subfolder of Downloads or Desktop (~/Downloads/x/), hidden folders left out
    dl = tmp / "Downloads"
    (dl / "x").mkdir(parents=True)
    (dl / ".cache").mkdir()
    (dl / "note.txt").write_bytes(b"")
    deep = dl / "x" / "photocraft-0.24.6-linux-x86_64.AppImage"
    deep.write_bytes(b"")
    deep.chmod(0o755)
    assert launcher.nested_roots([dl, tmp / "missing"]) == [dl / "x"]
    assert launcher._find_photocraft_linux([dl]) is None, "one level only: the roots themselves"
    assert launcher._find_photocraft_linux([dl] + launcher.nested_roots([dl])) == str(deep)


def main():
    args_checks()
    control_port_checks()
    configured_path_checks()
    tilde_checks()
    find_checks()
    linux_find_checks()
    appimage_checks()
    appimage_first_time_checks()
    flatpak_checks()
    desktop_checks()
    launch_checks()
    start_checks()
    shortcut_checks()
    cli_checks()
    print("ALL OK (launcher)")


if __name__ == "__main__":
    main()
