"""Unit tests for the NoBlankPrintPVM CPython source patcher."""

from __future__ import annotations

import importlib.util
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PATCHER_PATH = PROJECT_ROOT / "scripts" / "patch_cpython.py"


def _load_patcher():
    spec = importlib.util.spec_from_file_location("patch_cpython", PATCHER_PATH)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestNoBlankPrintPatcher(unittest.TestCase):
    def _create_mock_cpython(self, root: Path) -> None:
        (root / "Include").mkdir(parents=True)
        (root / "Python").mkdir(parents=True)

        (root / "Include" / "sysmodule.h").write_text(
            "PyAPI_FUNC(PyObject *) PySys_GetXOptions(void);\n#ifdef __cplusplus\n}\n#endif\n",
            encoding="utf-8",
        )
        (root / "Python" / "bltinmodule.c").write_text(
            "/*[clinic end generated code: output=38d8def56c837bcc input=ff35cb3d59ee8115]*/\n"
            "{\n"
            "    int i;\n"
            "    if (file == Py_None) {\n",
            encoding="utf-8",
        )
        (root / "Python" / "sysmodule.c").write_text(
            "static PyMethodDef sys_methods[] = {\n    {NULL, NULL}\n};\n",
            encoding="utf-8",
        )

    def test_patch_cpython_applies_and_is_idempotent(self) -> None:
        mod = _load_patcher()
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            self._create_mock_cpython(repo)
            with redirect_stdout(io.StringIO()):
                mod.apply_patch(str(repo))

            self.assertIn("pvm_block_empty_print", (repo / "Include" / "sysmodule.h").read_text(encoding="utf-8"))
            self.assertIn("NoBlankPrintPVM: blank output blocked", (repo / "Python" / "bltinmodule.c").read_text(encoding="utf-8"))
            self.assertIn("sys_set_block_empty_print", (repo / "Python" / "sysmodule.c").read_text(encoding="utf-8"))

            snapshot = (repo / "Python" / "bltinmodule.c").read_text(encoding="utf-8")
            with redirect_stdout(io.StringIO()):
                mod.apply_patch(str(repo))
            self.assertEqual((repo / "Python" / "bltinmodule.c").read_text(encoding="utf-8"), snapshot)

    def test_patch_cpython_fails_when_anchor_missing(self) -> None:
        mod = _load_patcher()
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            self._create_mock_cpython(repo)
            (repo / "Python" / "bltinmodule.c").write_text("// missing anchor\n", encoding="utf-8")
            with self.assertRaises(RuntimeError):
                with redirect_stdout(io.StringIO()):
                    mod.apply_patch(str(repo))


if __name__ == "__main__":
    unittest.main()
