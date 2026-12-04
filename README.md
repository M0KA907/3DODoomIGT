# 3DO Doom IGT Patcher

Adds an in-game timer (IGT) to the retail 3DO Doom level results screen.

- Starts on the first playable frame.
- Stops when the exit is accepted.
- Excludes pauses, loading and intermissions.
- Resets on retry.

## Requirements

- Python 3.10+
- GNU Arm Embedded Binutils (`arm-none-eabi`)
- [3DO Disc Tool](https://github.com/trapexit/3dt/releases) (3dt v1.7.0 tested)
- Unmodified **Doom (USA, Japan)** ISO or single-track Mode 1 BIN

Both external tools must be on your PATH. Alternatively, set `DOOM_IGT_3DT` to the 3dt executable.

## Usage

```bash
git clone https://github.com/M0KA907/3DODoomIGT.git
cd 3DODoomIGT
python3 src/patcher.py
```

Open the local web interface, drop in your disc image and save the patched ISO.

### CLI

```bash
python3 src/patcher.py "retail.iso" "Doom-IGT.iso"
```

The patcher validates the original image, signs and verifies the output, and leaves the original untouched.

## Compatibility

- **Emulation:** Load the patched ISO in Opera.
- **Hardware:** Burn the ISO to CD-R as a finalized Mode 1 data track and verify the disc before use.

## License

[MIT](LICENSE) — patcher and timer code only. No copyrighted game data or BIOS files included.
