# tags: photocraft
"""The picture without a copy (docs/plan/live-malen.md): without a mask and hidden layers _export saves the open document
directly (app.save, no image.duplicate); a failed save or an open dialog falls back to the copy.

    python tests/test_export_direct.py
"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pccomfy import testguard  # noqa: E402

testguard.isolate_home()
from PIL import Image  # noqa: E402
from pccomfy.bridge import Bridge  # noqa: E402
from pccomfy.photocraft import PhotoCraftError  # noqa: E402


class FakePC:
    headless = False

    def __init__(self, ex: Path, dialogs=(), fail=False, hidden=False):
        self.ex, self.dialogs, self.fail, self.log = ex, list(dialogs), fail, []
        self.layers = [{"id": 1, "visible": True}] + ([{"id": 2, "visible": False}] if hidden else [])

    def document(self):
        return {"quickMask": False, "layers": self.layers}

    def execute(self, command, params=None):
        self.log.append(command)
        return {}

    def save(self, name):
        self.log.append("save")
        if self.fail:
            raise PhotoCraftError("no")
        Image.new("RGB", (4, 3), "red").save(self.ex / name)

    def call(self, command, params=None):
        return {"dialogs": self.dialogs}

    def close_active(self):
        self.log.append("close")

    def activate(self, i):
        pass


def run(**kw):
    with tempfile.TemporaryDirectory() as d:
        pc = FakePC(Path(d), **kw)
        b = Bridge.__new__(Bridge)
        b.pc, b._preview, b.exchange, b._tmp = pc, None, Path(d), []
        try:
            b._export(1, "t", need_mask=False)
        except Exception:
            pass
        return pc.log


def main():
    assert run() == ["save"], run()
    log = run(fail=True)
    assert "image.duplicate" in log, log
    log = run(dialogs=[{"id": "flatten"}])
    assert "image.duplicate" in log, log
    assert "image.duplicate" in run(hidden=True)
    print("ok")


main()
