#!/usr/bin/env python3
"""Assemble the MacBook9,1 DKMS source bundle for the verified HWE ABI."""

import argparse
import gzip
import hashlib
from pathlib import Path
import runpy
import shutil
import subprocess
import tarfile
import tempfile


RELEASE = Path(__file__).resolve().parent
REPO = RELEASE.parents[1]
KERNEL = "7.0.0-44-generic"
SOURCE = "linux-hwe-7.0"
SOURCE_VERSION = "7.0.0-44.44~24.04.1"
DSC_SHA256 = "04d5f9aa67ffefe76a1cf476b5c05feb51a3aeee6844eb9cd4ec1f0878eedf3f"
MODULE = "macbook12-audio-driver-0.2.macbook91.1"
TOP_LEVEL = "macbook91-cs4208-zorin-hwe-7.0.0-44"
CODEC_HASHES = {
    "cs420x.c": "e0a2a17b438f8a873d78a03efc72180bdbf11dddd3e1d73af90e5657a5261390",
    "patch_cirrus_a1534_setup.h": "2ae9ab3f200c5d1d123c8aea95f2b619b39209cedeadfe15c21e2ca85b0d8f20",
    "patch_cirrus_a1534_macbook91.h": "ba384c1c9509159cf39bc3fe6f6d9851fc203bd573bfbe27c4c1f49e9f45103e",
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def assemble(bundle, cache):
    hwe = runpy.run_path(str(REPO / "prepare.ubuntu-hwe.py"))
    dsc = f"{SOURCE}_{SOURCE_VERSION}.dsc"
    cache.mkdir(parents=True, exist_ok=True)
    hwe["fetch"](f"{hwe['POOL']}/{SOURCE}/{dsc}", cache / dsc, DSC_SHA256)
    module = bundle / MODULE
    build = module / "build"
    hwe["prepare"](SOURCE, SOURCE_VERSION, KERNEL, build, cache)
    (build / "ubuntu-hwe-source.txt").rename(bundle / "ubuntu-hwe-source.txt")
    codec = build / "hda/codecs/cirrus"

    for name in CODEC_HASHES:
        if name != "cs420x.c":
            shutil.copyfile(REPO / "patch_cirrus" / name, codec / name)
    subprocess.run(
        ["patch", "--batch", "--forward", "--fuzz=0", "-p1", "-d", str(codec)],
        input=(RELEASE / "cs4208.patch").read_bytes(),
        check=True,
    )
    for name, expected in CODEC_HASHES.items():
        if digest(codec / name) != expected:
            raise RuntimeError(f"Packaged source does not match the verified build: {name}")

    shutil.copyfile(REPO / "patch_cirrus/Makefile_cs420x", codec / "Makefile")
    shutil.copyfile(REPO / "Makefile_cs420x", module / "Makefile")
    shutil.copyfile(RELEASE / "dkms.conf", module / "dkms.conf")
    shutil.copyfile(RELEASE / "README.md", bundle / "README.md")
    shutil.copyfile(REPO / "COPYING", bundle / "COPYING")
    shutil.copyfile(REPO / "contrib/wireplumber/configure-macbook91-audio.py",
                    bundle / "configure-macbook91-audio.py")
    files = sorted(path for path in bundle.rglob("*") if path.is_file())
    (bundle / "SHA256SUMS").write_text(
        "".join(f"{digest(path)}  {path.relative_to(bundle).as_posix()}\n" for path in files)
    )


def tar_metadata(member):
    member.uid = member.gid = 0
    member.uname = member.gname = "root"
    member.mtime = 0
    member.mode = 0o755 if member.isdir() else 0o644
    return member


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Destination .tar.gz")
    parser.add_argument("--cache", type=Path, help="Directory for the Ubuntu source archives")
    options = parser.parse_args()
    output = options.output.resolve()
    if output.exists():
        raise SystemExit(f"Destination exists: {output}")
    with tempfile.TemporaryDirectory(prefix=".macbook91-release-", dir=output.parent) as temp:
        scratch = Path(temp)
        bundle = scratch / TOP_LEVEL
        assemble(bundle, options.cache.resolve() if options.cache else scratch / "cache")
        archive = scratch / output.name
        with archive.open("wb") as stream, gzip.GzipFile(
            filename="", mode="wb", fileobj=stream, mtime=0
        ) as compressed, tarfile.open(fileobj=compressed, mode="w") as tar:
            tar.add(bundle, arcname=TOP_LEVEL, filter=tar_metadata)
        archive.rename(output)
    print(f"{digest(output)}  {output.name}")


if __name__ == "__main__":
    main()
