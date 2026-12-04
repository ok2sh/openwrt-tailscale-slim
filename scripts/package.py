"""Build tailscale and tailscaled ipk files and an opkg Packages index."""
import gzip
import hashlib
import io
import os
import sys
import tarfile

files, binary, version, arch, outdir = sys.argv[1:6]
MTIME = 0

POSTINST = """#!/bin/sh
[ -n "$IPKG_INSTROOT" ] && exit 0
/etc/init.d/tailscale enable
/etc/init.d/tailscale restart
exit 0
"""

PRERM = """#!/bin/sh
[ -n "$IPKG_INSTROOT" ] && exit 0
[ "$1" = remove ] || exit 0
/etc/init.d/tailscale stop
/etc/init.d/tailscale disable
exit 0
"""


def read(path):
    with open(path, "rb") as f:
        return f.read()


def tar_gz(entries):
    buf = io.BytesIO()
    with gzip.GzipFile(fileobj=buf, mode="wb", mtime=MTIME) as gz:
        with tarfile.open(fileobj=gz, mode="w", format=tarfile.GNU_FORMAT) as tar:
            for name, kind, mode, data in entries:
                info = tarfile.TarInfo("./" + name if name else ".")
                info.mtime = MTIME
                info.mode = mode
                info.uname = info.gname = "root"
                if kind == "dir":
                    info.type = tarfile.DIRTYPE
                    tar.addfile(info)
                elif kind == "link":
                    info.type = tarfile.SYMTYPE
                    info.linkname = data
                    tar.addfile(info)
                else:
                    info.size = len(data)
                    tar.addfile(info, io.BytesIO(data))
    return buf.getvalue()


def dirs_for(paths):
    seen = []
    for p in paths:
        parts = p.split("/")[:-1]
        for i in range(1, len(parts) + 1):
            d = "/".join(parts[:i])
            if d not in seen:
                seen.append(d)
    return [(d + "/", "dir", 0o755, None) for d in seen]


def ipk(name, depends, desc, data, conffiles=None, scripts=None):
    paths = [e[0] for e in data]
    data_entries = [("", "dir", 0o755, None)] + dirs_for(paths) + data
    size = sum(len(e[3]) for e in data if e[1] == "file")
    control = (
        f"Package: {name}\nVersion: {version}\nDepends: {depends}\n"
        f"Source: https://github.com/ok2sh/openwrt-tailscale-slim\n"
        f"License: BSD-3-Clause\nSection: net\nArchitecture: {arch}\n"
        f"Installed-Size: {size}\nDescription: {desc}\n"
    )
    ctl = [("", "dir", 0o755, None), ("control", "file", 0o644, control.encode())]
    if conffiles:
        ctl.append(("conffiles", "file", 0o644, ("\n".join(conffiles) + "\n").encode()))
    for sname, body in (scripts or {}).items():
        ctl.append((sname, "file", 0o755, body.encode()))
    outer = tar_gz([
        ("", "dir", 0o755, None),
        ("debian-binary", "file", 0o644, b"2.0\n"),
        ("data.tar.gz", "file", 0o644, tar_gz(data_entries)),
        ("control.tar.gz", "file", 0o644, tar_gz(ctl)),
    ])
    fname = f"{name}_{version}_{arch}.ipk"
    with open(os.path.join(outdir, fname), "wb") as f:
        f.write(outer)
    return control.replace("Description:", f"Filename: {fname}\nSize: {len(outer)}\n"
                           f"SHA256sum: {hashlib.sha256(outer).hexdigest()}\nDescription:")


os.makedirs(outdir, exist_ok=True)
index = [
    ipk(
        "tailscaled",
        "libc, kmod-tun",
        "Slim Tailscale daemon with the CLI built in.",
        [
            ("usr/sbin/tailscaled", "file", 0o755, read(binary)),
            ("etc/init.d/tailscale", "file", 0o755, read(os.path.join(files, "tailscale.init"))),
            ("etc/config/tailscale", "file", 0o600, read(os.path.join(files, "tailscale.conf"))),
            ("lib/upgrade/keep.d/tailscaled", "file", 0o644, b"/etc/tailscale/\n"),
        ],
        conffiles=["/etc/config/tailscale"],
        scripts={"postinst": POSTINST, "prerm": PRERM},
    ),
    ipk(
        "tailscale",
        f"libc, tailscaled (={version})",
        "Tailscale CLI, a link to the tailscaled binary.",
        [("usr/sbin/tailscale", "link", 0o777, "tailscaled")],
    ),
]
packages = "\n".join(index).encode()
with open(os.path.join(outdir, "Packages"), "wb") as f:
    f.write(packages)
with open(os.path.join(outdir, "Packages.gz"), "wb") as f:
    f.write(gzip.compress(packages, mtime=MTIME))
