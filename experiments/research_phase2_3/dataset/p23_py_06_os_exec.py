# Copyright PyCQA and Bandit Contributors. Licensed under the Apache License, Version 2.0.
# Source: https://github.com/PyCQA/bandit/blob/cc4f8e86a50b6c9b7ca45d94125830e2d8432633/bandit/examples/os-exec.py
# Modified by Muhammad Abdullah Rashid (2026-12): normalized trailing blank line (public-export §4(b) notice).

import os

os.execl(path, arg0, arg1)
os.execle(path, arg0, arg1, env)
os.execlp(file, arg0, arg1)
os.execlpe(file, arg0, arg1, env)
os.execv(path, args)
os.execve(path, args, env)
os.execvp(file, args)
os.execvpe(file, args, env)
