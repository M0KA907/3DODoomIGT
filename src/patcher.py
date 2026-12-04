#!/usr/bin/env python3
"""Build a signed Doom 3DO timer disc from a verified local retail image."""

import argparse
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import secrets
import shutil
import struct
import subprocess
import tempfile
import webbrowser


SOURCE = Path(__file__).resolve().parent
ISO_SIZE = 210_636_800
BIN_SIZE = 241_903_200
RETAIL_SHA256 = "f7cdc1031a1e6497c59cc694bd78abec3ab101af9044533f805ec79162b19410"
EXEC_SHA256 = "1e8d5c7a93460dcc9498f3b3b209c15867612f4b5b736174814a24cd5d2745ca"
EXEC_OFFSET = 78604 * 2048
EXEC_LENGTH = 227396
RESULT_NAME = "Doom (3DO) - IGT.iso"


def tool(name, override=None):
    command = shutil.which(os.environ.get(override, name) if override else name)
    if command is None:
        hint = f" or set {override}" if override else ""
        raise ValueError(f"Install {name} and put it on PATH{hint}.")
    return command


def run(command, *arguments):
    result = subprocess.run([command, *map(str, arguments)], capture_output=True, text=True)
    if result.returncode:
        raise ValueError(result.stderr.strip() or result.stdout.strip() or f"{Path(command).name} failed.")
    return result.stdout


def retail_iso(source, size, target):
    if size not in (ISO_SIZE, BIN_SIZE):
        raise ValueError("Choose the unmodified retail Doom (USA, Japan) Mode 1 BIN or ISO.")
    digest = hashlib.sha256()
    with target.open("wb") as output:
        sector_size = 2048 if size == ISO_SIZE else 2352
        remaining = size
        while remaining:
            count = min(sector_size * 512, remaining)
            data = source.read(count)
            if len(data) != count:
                raise ValueError("The disc image ended before the expected size.")
            remaining -= count
            if sector_size == 2352:
                data = b"".join(data[i + 16:i + 2064] for i in range(0, count, 2352))
            digest.update(data)
            output.write(data)
    if digest.hexdigest() != RETAIL_SHA256:
        raise ValueError("The image checksum does not match the supported retail Doom disc.")


def assemble(work):
    obj, elf = work / "timer.o", work / "timer.elf"
    run(tool("arm-none-eabi-as"), "-EB", "-o", obj, SOURCE / "timer.s")
    run(tool("arm-none-eabi-ld"), "-EB", "-T", SOURCE / "timer.ld", "-o", elf, obj)
    objcopy = tool("arm-none-eabi-objcopy")
    sections = {}
    for name in ("startup", "zero", "timer"):
        path = work / f"{name}.bin"
        run(objcopy, "-O", "binary", "-j", f".{name}", elf, path)
        sections[name] = path.read_bytes()
    symbols = {}
    for line in run(tool("arm-none-eabi-nm"), "-n", elf).splitlines():
        address, _, name = line.split(maxsplit=2)
        symbols[name] = int(address, 16)
    return sections, symbols


def inject(image, sections, symbols):
    with image.open("r+b") as disc:
        disc.seek(EXEC_OFFSET)
        exe = bytearray(disc.read(EXEC_LENGTH))
        if hashlib.sha256(exe).hexdigest() != EXEC_SHA256:
            raise ValueError("Unexpected retail executable.")
        for name, offset, capacity in (("startup", 0x34380, 0x80), ("zero", 0xc0, 0x40), ("timer", 0x34400, 0x300)):
            payload = sections[name]
            if len(payload) > capacity:
                raise ValueError(f"Timer section {name} exceeds reserved space.")
            if name == "timer":
                payload = payload.ljust(capacity, b"\0")
            exe[offset:offset + len(payload)] = payload

        def patch_word(offset, expected, value):
            if struct.unpack_from(">I", exe, offset)[0] != expected:
                raise ValueError(f"Unexpected instruction at offset {offset:#x}.")
            struct.pack_into(">I", exe, offset, value)

        patch_word(0x20, 0x3afd0, 0x3b2d0)  # Reserve a further 0x300 bytes for the timer.
        hooks = (
            (0x0008, 0xeb00000c, "startup", True),
            (0xa3f8, 0xeb0024f0, "reset_clock", True),
            (0xa3b0, 0xeb002108, "first_frame", True),
            (0xa220, 0xe5c1000c, "toggle_pause", False),
            (0x42ec, 0xe3a01002, "normal_exit", False),
            (0x42fc, 0xe3a01003, "secret_exit", False),
            (0xa424, 0xebffff11, "stop_level", True),
            (0x4d1c, 0xea0036ad, "draw_clock", False),
        )
        for offset, expected, symbol, link in hooks:
            displacement = (symbols[symbol] - offset - 8) // 4
            opcode = 0xeb000000 if link else 0xea000000
            patch_word(offset, expected, opcode | (displacement & 0xffffff))
        disc.seek(EXEC_OFFSET)
        disc.write(exe)


def patch(source, size, work):
    unsigned, signed = work / "retail.iso", work / RESULT_NAME
    retail_iso(source, size, unsigned)
    sections, symbols = assemble(work)
    inject(unsigned, sections, symbols)
    disc_tool = tool("3dt", "DOOM_IGT_3DT")
    run(disc_tool, "sign", "--mark=false", unsigned, "-o", signed)
    run(disc_tool, "verify", signed)
    return signed


class PatcherServer(ThreadingHTTPServer):
    def __init__(self):
        super().__init__(("127.0.0.1", 0), PatcherHandler)
        self.route = f"/{secrets.token_urlsafe(24)}"
        self.url = f"http://127.0.0.1:{self.server_port}{self.route}"


class PatcherHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != self.server.route:
            self.send_error(404)
            return
        page = (SOURCE / "index.html").read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(page)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(page)

    def do_POST(self):
        if self.path != self.server.route or self.headers.get("X-Local-Patch") != "1":
            self.send_error(404)
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            with tempfile.TemporaryDirectory(prefix="doom-igt-") as folder:
                signed = patch(self.rfile, size, Path(folder))
                self.send_response(200)
                self.send_header("Content-Type", "application/octet-stream")
                self.send_header("Content-Disposition", f'attachment; filename="{RESULT_NAME}"')
                self.send_header("Content-Length", str(signed.stat().st_size))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                with signed.open("rb") as output:
                    shutil.copyfileobj(output, self.wfile)
        except ValueError as error:
            body = str(error).encode()
            self.send_response(422)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            return


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="?", type=Path, help="Retail 2048-byte ISO or 2352-byte BIN")
    parser.add_argument("output", nargs="?", type=Path, help="New signed ISO path")
    parser.add_argument("--no-open", action="store_true", help="Print the local patcher URL without opening a browser")
    args = parser.parse_args()
    if bool(args.input) != bool(args.output):
        parser.error("Supply both input and output, or launch without positional arguments.")
    try:
        if args.input is None:
            with PatcherServer() as server:
                print(server.url, flush=True)
                if not args.no_open:
                    webbrowser.open(server.url)
                server.serve_forever()
        else:
            if args.output.exists():
                raise ValueError("Choose a new output path.")
            with tempfile.TemporaryDirectory(prefix="doom-igt-") as folder:
                with args.input.open("rb") as source:
                    signed = patch(source, os.fstat(source.fileno()).st_size, Path(folder))
                with args.output.open("xb") as output, signed.open("rb") as built:
                    shutil.copyfileobj(built, output)
                print(args.output)
    except (ValueError, OSError) as error:
        parser.exit(1, f"{error}\n")
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
