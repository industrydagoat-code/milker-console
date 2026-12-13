"""Create and restore password-encrypted copies. Never replace an existing target."""

import os, tempfile, sqlite3, getpass, argparse
from contextlib import closing
from pathlib import Path
from store import backup


def archive(src, dest, password, restore=False):
    if not password or "\n" in password:
        raise ValueError("nonempty single-line passphrase required")
    if not Path(src).is_file():
        raise ValueError("missing source")
    with tempfile.TemporaryDirectory(dir=Path(dest).parent) as tmp:
        sql = Path(tmp) / "consistent.sqlite"
        enc = Path(tmp) / "private.qcm"
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
        from cryptography.exceptions import InvalidTag

        version = b"QCM04A"
        if restore:
            data = Path(src).read_bytes()
            if not data.startswith(version):
                raise ValueError("unsupported archive")
            salt, nonce = data[6:22], data[22:34]
        else:
            salt, nonce = os.urandom(16), os.urandom(12)
        header = version + salt + nonce
        key = Scrypt(salt=salt, length=32, n=2**16, r=8, p=1).derive(password.encode())
        cipher = AESGCM(key)
        if restore:
            try:
                sql.write_bytes(cipher.decrypt(nonce, data[34:], header))
            except InvalidTag:
                raise ValueError("bad password or archive") from None
        else:
            backup(src, sql)
            enc.write_bytes(header + cipher.encrypt(nonce, sql.read_bytes(), header))
        if restore:
            with closing(sqlite3.connect(sql)) as c:
                if c.execute("pragma integrity_check").fetchone()[0] != "ok":
                    raise ValueError("bad database")
                c.execute("select id from milker_state")
        os.chmod(sql if restore else enc, 0o600)
        os.link(sql if restore else enc, dest)


if __name__ == "__main__":
    os.umask(0o077)
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["backup", "restore"])
    p.add_argument("source")
    p.add_argument("target")
    args = p.parse_args()
    pw = getpass.getpass("Passphrase: ")
    if args.action == "backup" and pw != getpass.getpass("Confirm: "):
        raise SystemExit("Mismatch")
    archive(args.source, args.target, pw, args.action == "restore")
