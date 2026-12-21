# CORRAL — an area-claiming game for the TRS-80 Model I

Corral is sort of patterned after the 1981 game Qix, where the goal is to draw lines to enclose most of the screen (fence in your corral) while avoiding roaming characters (rustlers and sparks).

You own the lit land around the edge of a dark prairie. Ride out into the dark to
string a fence. When you get back to your land, the fence closes, and every
enclosed patch with no spark in it becomes yours. Claim 75% to clear the level.

* **Arrow keys** move. On your own land you can go anywhere and stop at will.
* Out on the prairie you move only while you hold a key, and you can turn but
  not reverse. **Stand still for more than about 0.7 seconds and the fuse
  lights.** It starts where your fence left your land and burns along the fence
  toward you at about a third of your riding speed, for as long as you wait
  (`FUSEDELAY` and `FUSERATE` in `corral.asm` set the timing). It holds its place while you ride, goes out when you
  close the fence, and costs a life if it reaches you.
* A **spark** (lit dot) touching your unfinished fence costs a life. So does
  running into your own fence.
* After you lose a life the game waits about 1.3 seconds, then until you let
  go of the arrow keys, before your next life starts (`RESPAWNDLY` in
  `corral.asm` sets the wait). A key you were still holding when you died, or
  one an emulator replays late, can't steer you straight into trouble.
* From level 2, **rustlers** (a flickering `*` `+` `X`) prowl your land and follow its edges.
  Don't let one get next to you.
* Points: 1 per cell claimed, plus a 500-point bonus per level and 100 more for
  each percent over 75.
* During play: **P** pauses (P or ENTER resumes), **H** shows the How To Play
  page (H or ENTER goes back to the game), **S** turns the sound off and on.
  **BREAK** returns to the title screen, even while paused. Reset the machine
  to exit.
* The title screen alternates between a pasture picture (8 seconds) and the
  **TOP HANDS** high-score table (6 seconds) until you press ENTER. ENTER then
  shows the directions, which stay up until you press ENTER again to start. A score good enough
  for the table asks for your initials at game over (type letters, LEFT arrow
  erases, ENTER finishes). Run from disk (`CORRAL.CMD`), the game then asks
  "SAVE SCORES TO DISK? (Y/N)". Y writes the table to the file `CORRAL/HI`;
  N keeps it for this session only. The file is loaded at startup. If the
  save fails, "DISK ERROR - SCORES NOT SAVED" shows briefly. The tape version never touches the
  disk; its table lasts until the program is reloaded.

Requirements: Model I, 16K, Level II BASIC (tape) or any DOS (disk).

## Files

| File | Use |
|---|---|
| `CORRAL.CMD` | DOS load module. Copy it to a disk and type `CORRAL` at the DOS prompt. It starts at 5300h, which marks it as running under DOS. |
| `corral.cas` | Level II SYSTEM tape. Type `SYSTEM`, answer `CORRAL`, then `/` and ENTER. It starts at 5305h and never calls DOS. |
| `corral.dsk` | Model I data disk (JV1: 35 tracks, single sided, single density) holding `CORRAL/CMD` and `CORRAL/HI` (the high-score file, so scores are saved on this disk). Boot your DOS in drive 0, put this in drive 1 and type `CORRAL`. It isn't bootable; if booted, it says so. Made by `mkdisk.py`. |
| `corral.bin` | Raw memory image for 5200h, entry point 5300h. |
| `corral.asm` | Z80 source (pasmo syntax). |
| `build.py` | Generates the tables and text, assembles, and writes `.CMD` and `.CAS`. |
| `splash.py` | Draws the title picture. Run it on its own for a PNG preview. |
| `test/` | Headless test harness using the `z80` Python emulator package. |

Emulators such as trs80gp, sdltrs and xtrs load `.cas` and `.cmd` files directly.
Sound goes out through the cassette port, as on the real machine.

## Building

```bash
sudo apt-get install pasmo
python3 build.py
```

## How it works

* The playfield is the Model I's 128×48 block-graphics screen. Character row 0
  is the status line, leaving 128×45 pixels for play.
* A 6 KB map in RAM at 6800h keeps one byte per pixel:
  open, land, fence, fill-mark, or off-limits. Each fence cell also records the
  direction you left it in, which is the path the fuse follows.
* When a fence closes, a scanline flood fill starts from every spark and marks
  everything the sparks can reach. One pass then turns every unmarked open cell
  (and the fence) into land. The fill's inner loop has four copies, which
  remember whether the rows above and below already have a pending seed. That
  keeps it to roughly 100 cycles per cell on the 1.77 MHz Z80. If the
  72-entry work stack fills up, the fill rescans the map for open cells
  touching marked ones and carries on, so the result is always exact.
* Sparks and rustlers share one bounce routine. Each can only pass through its
  own kind of cell (open prairie or land), and slides along one-pixel corridors
  when it can't move diagonally.
* Sparks are single dots. Rustlers are drawn as text characters over their
  2×3-pixel character cell; each cycles through `* + X +` out of step with
  the others. Erasing an enemy rebuilds its whole cell from the map, and
  single-pixel drawing (player, sparks, fence, fuse) leaves a character cell
  alone.
* The title picture is run-length packed: 01h–1Fh is a run of blank cells,
  `00 n v` is n copies of v, and `00 00` ends it. Text strings pack runs of
  spaces the same way.
* There are no interrupts. Frame timing is a busy-wait loop (`FRAMEDLY` in
  `corral.asm`), giving about 35 frames per second. Raise the value to slow the
  game down.

## Memory map

| Address | Contents |
|---|---|
| 5200h–52FFh | Pixel-addressing tables (page aligned); their spare bytes hold the high-score table, the file name and signature, and some variables |
| 5300h–67F7h | Code, text, title picture (run-length packed) and variables |
| 6800h–688Fh | Flood-fill work stack, 72 entries (map rows 0–1, which the game never reads) |
| 6890h–68BFh | Enemy table |
| 68C0h–68FFh | Z80 stack |
| 6900h–7FFFh | Playfield map, rows 2–47. While the high scores load or save, 7C00h–7FFFh holds the DOS file block, sector buffer and a stack for the DOS calls. |

## Tests

```bash
pip install z80 pillow
cd test
python3 run3.py   # claims and fill timing
python3 run4.py   # level clear, rustlers, crossing your own fence
python3 run5.py   # game over, restart, BREAK
python3 run6.py   # the fuse
python3 run7.py   # high-score entry and the title-screen cycle
python3 run8.py   # title -> directions -> game flow
python3 run9.py   # fuse lighting delay and burn speed
python3 run10.py  # P pause, H help, S sound
python3 run11.py  # high scores on disk, with a fake DOS (fakedos.py)
python3 run12.py  # dying leaves the sparks alone
python3 run13.py  # rustler characters and spark dots never leave marks; splash unpacks exactly
python3 run14.py  # after a lost life: a pause, and a held arrow can't steer the next life
python3 test_flood.py   # flood fill vs. a reference, including overflow
python3 verify_files.py
```

## Disk high scores: how it works

`CORRAL.CMD` uses the standard Model I DOS entry points shared by TRSDOS 2.3,
LDOS and NEWDOS/80: FSPEC 441Ch, INIT 4420h, OPEN 4424h, CLOSE 4428h,
READ 4436h and WRITE 4439h. The file is one 256-byte record: the signature
`CRL1`, then the 30-byte table. A file without the signature is ignored.
The game normally runs with interrupts off, so each DOS call turns them back
on and runs on its own stack in the idle playfield-map RAM.

Saving opens `CORRAL/HI` with OPEN first. With no drive given, the DOS
searches drive 0, then 1 and so on, so it finds the copy on the game disk.
Only if there is no `CORRAL/HI` on any drive does it use INIT to create one
(on the first drive the DOS picks, usually drive 0). Loading finds the file
the same way, so a stray `CORRAL/HI` on the DOS disk in drive 0 wins over the
game disk's copy: remove it with `KILL CORRAL/HI:0`.

## License

MIT, see [LICENSE](LICENSE).
