"""Jalankan pytest dengan keluaran ringkas dan berwarna, cocok untuk layar sempit (Termux).

Pemakaian:
    python run_tests.py              # semua tes
    python run_tests.py tests/test_x.py
    TEST_COLS=56 python run_tests.py # ubah lebar kolom
"""
import os
import re
import subprocess
import sys

COLS = int(os.environ.get("TEST_COLS", "48"))

RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"
RED = "\033[31m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
CYAN = "\033[36m"


def colorize(line):
    stripped = line.rstrip("\n")

    header = re.match(r"^=+ (.+?) =+$", stripped)
    if header:
        title = header.group(1)
        color = RED if re.search(r"FAILURES|ERROR", title) else CYAN
        return f"{BOLD}{color}── {title} ──{RESET}"

    name = re.match(r"^_+ (.+?) _+$", stripped)
    if name:
        return f"{BOLD}{RED}✗ {name.group(1)}{RESET}"

    if re.match(r"^[.FEsx]+\s*\[\s*\d+%\]$", stripped) or re.match(r"^[.FEsx]+$", stripped):
        out = []
        for ch in stripped:
            if ch == ".":
                out.append(f"{GREEN}.{RESET}")
            elif ch in "FE":
                out.append(f"{RED}{ch}{RESET}")
            elif ch in "sx":
                out.append(f"{YELLOW}{ch}{RESET}")
            elif ch == "%" or ch == "]" or ch == "[":
                out.append(f"{DIM}{ch}{RESET}")
            else:
                out.append(f"{DIM}{ch}{RESET}")
        return "".join(out)

    if stripped.startswith("FAILED"):
        return f"{RED}{stripped}{RESET}"
    if re.match(r"^E\s", stripped):
        return f"{RED}{stripped}{RESET}"
    if re.search(r"\d+ failed|\d+ error", stripped):
        return f"{BOLD}{RED}{stripped}{RESET}"
    if re.search(r"\d+ passed", stripped):
        return f"{BOLD}{GREEN}{stripped}{RESET}"
    return stripped


def main(argv):
    env = dict(os.environ)
    env["COLUMNS"] = str(COLS)
    env["PY_COLORS"] = "1"
    cmd = [
        sys.executable, "-m", "pytest", "-q",
        "--tb=short", "--color=yes", "-rfE",
        "-p", "no:cacheprovider",
        *argv,
    ]
    proc = subprocess.run(cmd, env=env, capture_output=True, text=True)
    text = proc.stdout + proc.stderr
    for line in text.splitlines():
        print(colorize(line))
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
