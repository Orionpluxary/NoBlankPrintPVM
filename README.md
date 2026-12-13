# NoBlankPrintPVM

CPython (`v3.16.0a2`) VM modification blocking empty `print()` and `print("")` calls inside `builtin_print_impl()` (`Python/bltinmodule.c`), with a standard-Python fallback SDK.

---

## Why It Exists

In CLI pipelines emitting NDJSON, CSV, or machine-readable logs, an accidental `print()` or `print("")` injects an empty newline (`\n`) into `stdout`. While Python-level wrappers monkey-patch `builtins.print` (and can miss cached `print` references imported earlier), `NoBlankPrintPVM` checks a C flag inside `Python/bltinmodule.c` before formatting or writing to `stdout`, raising `ValueError("NoBlankPrintPVM: blank output blocked")`. *(No microbenchmarks comparing C interception vs. Python monkey-patching were executed in this session.)*

---

## Quick Start

```bash
# 1. Clone this repository
git clone https://github.com/Orionpluxary/NoBlankPrintPVM.git
cd NoBlankPrintPVM

# 2. Option A: Install pre-built WSL/Linux SDK tarball into /opt/noblankprint-pvm -> /usr/local/bin/noblankprint-python
sudo bash scripts/install.sh

#    Option B: Clone pinned CPython (v3.16.0a2), patch, compile, and install from source
bash scripts/build.sh
```

Commands verified in this session against `/usr/local/bin/noblankprint-python`:

```bash
# Check runtime banner
noblankprint-python -c "import sys; print(sys.version)"

# Run basic demo (compare NoBlankPrintPVM vs. unmodified Python)
noblankprint-python examples/demo_basic.py
python3 examples/demo_basic.py

# Run runtime test suite and offline CPython patcher unit tests
noblankprint-python tests/test_noblankprint.py -v
python3 -m unittest tests/test_patcher.py -v
```

---

## Example Output

Observed in WSL Ubuntu against `/usr/local/bin/noblankprint-python` (`3.16.0a2+dev`):

```text
$ noblankprint-python -c "import sys; print(sys.version)"
3.16.0a2+dev (heads/main-dirty:8d3bdd3, Nov 24 2026, 17:37:18) [GCC 15.2.0]

$ noblankprint-python examples/demo_basic.py
[NoBlankPrintPVM] Checking runtime capabilities...
[Native Support] sys.set_block_empty_print is available!
[Step 1] Default state: False (blank prints allowed)

[Step 2] Enabling empty print blocking...
[Step 3] Valid print succeeded: Hello from NoBlankPrintPVM!
[Step 4] Intercepted empty print(): NoBlankPrintPVM: blank output blocked
[Step 5] Intercepted print(''): NoBlankPrintPVM: blank output blocked
Execution finished cleanly in 0.0000s with 0 memory leakage.

$ python3 examples/demo_basic.py
[NoBlankPrintPVM] Checking runtime capabilities...

🔴 [ERROR] Running under unmodified CPython runtime!
AttributeError: module 'sys' has no attribute 'set_block_empty_print'
To run with native PVM enforcement, use: noblankprint-python examples/demo_basic.py

$ noblankprint-python tests/test_noblankprint.py -v
...
----------------------------------------------------------------------
Ran 6 tests in 0.002s

OK

$ python3 -m unittest tests/test_patcher.py -v
test_patch_cpython_applies_and_is_idempotent ... ok
test_patch_cpython_fails_when_anchor_missing ... ok
----------------------------------------------------------------------
Ran 2 tests in 0.282s

OK
```

*(Note: `"with 0 memory leakage"` is literal text printed by `examples/demo_basic.py`; no Valgrind/ASan run was executed.)*

---

## How It Works

* `Include/sysmodule.h` & `Python/sysmodule.c`: Declare global `int pvm_block_empty_print` (default `0`) and expose `sys.set_block_empty_print(bool)` and `sys.get_block_empty_print()`.
* `Python/bltinmodule.c`: Inside `builtin_print_impl()`, when `pvm_block_empty_print == 1`, checks whether `args_length == 0` or a single argument has `PyUnicode_GET_LENGTH(arg) == 0`; if so, raises `ValueError("NoBlankPrintPVM: blank output blocked")` before buffer formatting or stdout writes.
* `src/noblankprint.py`: Exposes `prevent_blank_prints()`, `enable_blank_print_blocking()`, `disable_blank_print_blocking()`, `is_blank_print_blocking_enabled()`, and `is_native_pvm_supported()` (falling back to wrapping `builtins.print` on unpatched Python).

```mermaid
flowchart TD
    A["Python: print(*objects)"] --> B["C: builtin_print_impl()"]
    B --> C{"pvm_block_empty_print == 1?"}
    C -- No --> D["Write to stdout normally"]
    C -- Yes --> E{"0 args OR 1 empty str?"}
    E -- No --> D
    E -- Yes --> F["Raise ValueError('NoBlankPrintPVM: blank output blocked')"]
```

---

## Limitations

* **Scope:** Intercepts `print()` and `print("")` only; `sys.stdout.write("\n")`, `logging`, and whitespace-only prints (`print(" ")`) are still allowed.
* **Process-global flag:** `pvm_block_empty_print` is a global C `int` shared across threads rather than thread-local state.
* **Fallback caveat:** On unmodified Python, `src/noblankprint.py` wraps `builtins.print`, so any code holding an earlier reference to `print` keeps the unpatched builtin.
* **Pre-built runtime vs. source build:** Runtime tests above ran on the pre-built WSL `/opt/noblankprint-pvm` binary (`3.16.0a2+dev`); `scripts/patch_cpython.py` also applied cleanly against a fresh `v3.16.0a2` checkout.

---

## License

Dual-licensed (see [`LICENSE`](LICENSE)): original Python wrapper, patcher, scripts, examples, and tests use the MIT License; CPython C/header modifications inherit the Python Software Foundation License Version 2 (`PSFL-2.0`).

---

## Credits

* **Upstream CPython:** Built on [python/cpython (`v3.16.0a2`)](https://github.com/python/cpython/tree/v3.16.0a2), licensed under the [Python Software Foundation License Version 2 (`PSFL-2.0`)](https://github.com/python/cpython/blob/v3.16.0a2/LICENSE).
