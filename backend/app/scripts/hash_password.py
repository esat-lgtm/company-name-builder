"""Generate an `ADMIN_PASSWORD_HASH` value to put in .env.

Usage:
    python -m app.scripts.hash_password
    python -m app.scripts.hash_password 'my-strong-password'

Imports bcrypt directly so the script works even if Settings would refuse to
load (e.g. on a fresh production server where ADMIN_PASSWORD_HASH is still
empty).
"""
from __future__ import annotations

import getpass
import sys

from passlib.context import CryptContext


_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")


def main() -> int:
    if len(sys.argv) > 1:
        pw = sys.argv[1]
    else:
        pw = getpass.getpass("Password: ")
        confirm = getpass.getpass("Confirm:  ")
        if pw != confirm:
            print("Passwords do not match", file=sys.stderr)
            return 1
    if len(pw) < 12:
        print("WARNING: password is shorter than 12 characters", file=sys.stderr)
    print(_ctx.hash(pw))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
