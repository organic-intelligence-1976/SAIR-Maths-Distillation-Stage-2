#!/usr/bin/env python3
"""census.py — record which ATP/SAT/SMT/Lean tooling is installed (M0(e)).

Print a JSON report of optional executables on this machine. Installed tools
are probed for a version only when a version flag is known.
"""
import shutil, subprocess

TOOLS = {"eprover": ["--version"], "vampire": ["--version"], "twee": ["--version"],
         "prover9": [], "mace4": [], "z3": ["--version"], "cvc5": ["--version"],
         "paradox": [], "lean": ["--version"], "lake": ["--version"], "elan": ["--version"]}

def census():
    out = {}
    for t, args in TOOLS.items():
        path = shutil.which(t)
        ver = ""
        if path and args:
            try:
                ver = subprocess.run([t] + args, capture_output=True, text=True,
                                     timeout=10).stdout.strip().splitlines()[0][:80]
            except Exception:
                ver = "(present; version probe failed)"
        out[t] = {"installed": bool(path), "path": path, "version": ver}
    return out

if __name__ == "__main__":
    import json
    print(json.dumps(census(), indent=2))
