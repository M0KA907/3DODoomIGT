# 3DO Doom IGT Patcher

Add an in-game timer to the level results screen in retail 3DO Doom. The timer runs from the first playable frame until the game accepts the exit. It stops during pauses, resets on retry, and leaves loading and intermission time outside the result.

## Requirements

- Python 3.10 or newer.
- GNU Arm Embedded Binutils on your PATH (`arm-none-eabi-as`, `arm-none-eabi-ld`, `arm-none-eabi-objcopy`, and `arm-none-eabi-nm`).
- 3DO Disc Tool (`3dt`). Version 1.7.0 was tested. Put it on your PATH or set the `DOOM_IGT_3DT` environment variable to the full path to the executable. [3DO Disc Tool releases](https://github.com/trapexit/3dt/releases)
- Your own unmodified **Doom (USA, Japan)** 3DO disc image. Use a 2048-byte-per-sector ISO or the 2352-byte Mode 1 data BIN from a single-track BIN/CUE dump.
- A browser for drag and drop, and space for the temporary files and output ISO.

## Get started

Download or clone this repository and open a terminal in its directory.

```bash
git clone https://github.com/M0KA907/3DODoomIGT.git
cd 3DODoomIGT
python3 src/patcher.py
```

Open the local URL printed in the terminal if your browser does not open automatically. Drop your retail ISO or BIN onto the page and save **Doom (3DO) - IGT.iso**. The patcher checks the retail image and signs and verifies the new ISO on your computer. The input stays intact. Press Ctrl+C in the terminal when finished.

### Command line

```bash
python3 src/patcher.py "/path/to/retail-doom.iso" "Doom (3DO) - IGT.iso"
```

Choose a new output filename. If the input checksum fails, check that your dump is from the supported USA/Japan retail release.

### Play the patched game

Load the output ISO in a 3DO emulator such as Opera and finish a level to see the IGT result. For original hardware, burn the ISO as a single finalized Mode 1 data track on CD-R using your burning software's **Burn Image** option. Verify the written disc against the same ISO before testing it in the console.

## License

The original timer patch and patcher source are available under the [MIT License](LICENSE). Bring your own retail Doom disc image. Doom game data, BIOS files, disc images, and the external tools are outside this license.
