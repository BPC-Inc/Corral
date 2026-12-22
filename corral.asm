; =====================================================================
;  CORRAL - an area-claiming game for the TRS-80 Model I
;  Target: 16K RAM, Level II BASIC (tape) or any DOS (CMD file)
;  Assembler: pasmo   (build with: python3 build.py)
;
;  Screen: 64x16 characters; rows 1-15 used as 128x45 block pixels,
;  row 0 is the status line.
;
;  Memory map
;    5200h  tables (page aligned), then code and variables, to 67FFh
;    6800h  playfield map, 128 x 48 bytes (one byte per block pixel).
;           Rows 0-1 are never read as map, so they hold the stacks:
;    6800h  flood-fill work stack (grows up, 72 entries; on overflow
;           the fill rescans the map, so it stays exact)
;    6890h  enemy table (48 bytes)
;    68FFh  Z80 stack (grows down to 68C0h)
; =====================================================================

VIDEO     equ 3C00h
KEYROW6   equ 3840h         ; ENTER CLEAR BREAK UP DOWN LEFT RIGHT SPACE
MAP       equ 6800h
FSTK      equ 6800h         ; fill work stack: map rows 0-1, never read
FSTKEND   equ 6890h         ; (72 entries)
ents      equ 6890h         ; enemy table, MAXENT*ESIZE = 48 bytes, to 68BFh
STACKTOP  equ 6900h         ; Z80 stack: 68C0h-68FFh

; DOS high-score file. DOS calls run on their own stack, with the FCB
; and sector buffer, in the playfield map's RAM (idle at those times).
DOSFCB    equ 7C00h
DOSBUF    equ 7D00h
DOSSTK    equ 7FF0h
@FSPEC    equ 441Ch         ; HL = name text, DE = FCB
@INIT     equ 4420h         ; open or create: DE = FCB, HL = buffer, B = LRL
@OPEN     equ 4424h         ; open existing file, same registers
@CLOSE    equ 4428h         ; DE = FCB
@READ     equ 4436h         ; DE = FCB, HL = buffer
@WRITE    equ 4439h         ; DE = FCB, HL = buffer
; spare bytes in the page-aligned table at 5200h (filled by build.py)
hssig     equ ytab+48       ; 4-byte file signature
dosflag   equ ytab+52       ; 1 when started from CORRAL.CMD under DOS
savesp    equ ytab+53       ; 2 bytes
fname     equ ytab+112      ; "CORRAL/HI",0Dh
hstab     equ ytab+176      ; high-score table, 5 x (3 initials + 24-bit score)
msg_diskerr equ ytab+208
; more spare table bytes (all zero at load) used as variables
eflip     equ ytab+55
lastgk    equ ytab+56       ; in-game keys held last frame
fdelay    equ ytab+57       ; frames stood still before the fuse lights
fticks    equ ytab+58       ; frames since the fuse last moved
apage     equ ytab+59
hsslot    equ ytab+60
gipos     equ ytab+61
gilast    equ ytab+62
fovf      equ ytab+63
score     equ ytab+238      ; 3 bytes
tmpv      equ ytab+241      ; 3 bytes
giptr     equ ytab+244
giscr     equ ytab+246
claimed   equ ytab+248
newcells  equ ytab+250
fsp       equ ytab+252

EMPTY     equ 0             ; open prairie
LAND      equ 1             ; claimed land
TRAIL     equ 8             ; fence: 8 = newest cell, 8+d = left in direction d
MARK      equ 3             ; temporary flood-fill mark
OUTSIDE   equ 4             ; status-line rows, never enterable

MAXENT    equ 8
ESIZE     equ 6             ; x, y, dx, dy, type (0 spark, 1 rustler), last move
INTERIOR  equ 5418          ; 126 x 43 open cells at level start
TARGET    equ 4064          ; 75% of INTERIOR
FRAMEDLY  equ 1700          ; busy-wait per frame (tune for speed)
FUSEDELAY equ 25            ; frames standing still before the fuse lights
FUSERATE  equ 3             ; frames per fence cell the fuse burns
RESPAWNDLY equ 50           ; frames to wait after losing a life, before
                            ; the next one starts (then arrows must be up)

STAT_SCORE equ VIDEO+6
STAT_LEVEL equ VIDEO+23
STAT_LIVES equ VIDEO+35
STAT_PCT   equ VIDEO+49

HSCOL     equ 23            ; screen column of the high-score table

          org 5200h

; ---------------------------------------------------------------------
; Page-aligned lookup table for block-pixel addressing
;   +0..47    low byte of video row address for pixel row y
;   +64..111  high byte
;   +128..175 bit mask for (y mod 3), even x
; ---------------------------------------------------------------------
ytab:
          include "tables.inc"

; =====================================================================
dosentry: ld a,1                      ; CORRAL.CMD starts here
          ld (dosflag),a
start:    di                          ; corral.cas starts here
          ld sp,STACKTOP
          ld a,r
          ld l,a
          ld h,5Ah
          ld (seed),hl
          ld a,(dosflag)
          or a
          call nz,hsload

; Title: alternate the pasture picture (page 0) and the high scores
; (page 2) until ENTER, then show the directions until ENTER again.
title:    ld sp,STACKTOP                  ; (BREAK can arrive from inside calls)
          xor a
          ld (apage),a
attract:  ld a,(KEYROW6)              ; wait for ENTER to be released
          and 1
          jr nz,attract
at_loop:  ld a,(apage)
          or a
          jr nz,at2
          ld hl,splash                ; page 0: the pasture picture
          ld de,VIDEO
          call unrle
          ld bc,320
          jr at_wait
at2:      call drawhs                 ; page 2: high scores
          ld hl,msg_start
          ld de,VIDEO+15*64+22
          call prints
          ld bc,240
at_wait:  call waitt
          jr nz,at_how
          ld a,(apage)
          xor 2
          ld (apage),a
          jr at_loop
at_how:   call cls                    ; directions, until ENTER again
          ld hl,howtext
          call printlist
at_rel:   ld a,(KEYROW6)
          and 1
          jr nz,at_rel
at_hold:  ld bc,0                     ; 65536 frames, then just wait again
          call waitt
          jr z,at_hold

newgame:  ld hl,0
          ld (score),hl
          xor a
          ld (score+2),a
          ld a,3
          ld (lives),a
          ld a,1
          ld (level),a

newlevel: call initmap
          call initents
          ld a,64
          ld (px),a
          ld a,3
          ld (py),a
          xor a
          ld (drawing),a
          ld (dead),a
          ld (lvldone),a
          ld (pct),a
          ld (fuse),a
          ld hl,0
          ld (claimed),hl
          ld a,40
          ld (safe),a
          call cls
          call redraw_all
          call status
          ld hl,msg_level
          call banner
          ld a,(level)
          ld de,VIDEO+7*64+22+12
          call print2
          call startfx
          ld b,40
          call pause
          call redraw_all

; ---------------------------------------------------------------------
mainloop: ld hl,frame
          inc (hl)
          ld a,(KEYROW6)
          and 4                       ; BREAK
          jp nz,title
          call gamekeys
          call erase_ents
          call eraseplayer
          call erasefuse
          call pstep
          ld a,(dead)
          or a
          jp nz,died
          ld a,(lvldone)
          or a
          jp nz,levelup
          call ents_step
          call postcheck
          ld a,(dead)
          or a
          jp nz,died
          call draw_ents
          call drawfuse
          call drawplayer
          call delay
          jp mainloop

; ---------------------------------------------------------------------
died:     call draw_ents
          ld b,12
dd1:      push bc
          ld a,(px)
          ld d,a
          ld a,(py)
          ld e,a
          bit 0,b
          jr z,dd1a
          call drawinv
          jr dd1b
dd1a:     call drawcell
dd1b:     pop bc
          push bc
          ld a,b
          add a,a
          add a,a
          add a,a
          add a,40
          ld b,a
          ld c,30
          call beep
          ld b,2
          call pause
          pop bc
          djnz dd1
          ; pull up the unfinished fence (rows 3-47 only: rows 0-1 hold
          ; the stacks and the enemy table, which must not be touched)
          ld hl,MAP+3*128
          ld bc,45*128
dd2:      ld a,(hl)
          cp TRAIL
          jr c,dd3
          ld (hl),EMPTY
dd3:      inc hl
          dec bc
          ld a,b
          or c
          jr nz,dd2
          ld a,(drawing)
          or a
          jr z,dd4
          ld a,(sx)
          ld (px),a
          ld a,(sy)
          ld (py),a
          xor a
          ld (drawing),a
dd4:      xor a
          ld (dead),a
          ld (fuse),a
          ld a,50
          ld (safe),a
          ld hl,lives
          dec (hl)
          jr z,gameover
          call redraw_all
          call status
          ; give the player time to let go: wait, then wait for the
          ; arrow keys to come up, so a key still held (or queued by an
          ; emulator) doesn't steer the new life straight into trouble
          ld b,RESPAWNDLY
          call pause
dd5:      call delay
          ld a,(KEYROW6)
          bit 2,a                     ; BREAK still quits
          jp nz,title
          and 78h                     ; UP DOWN LEFT RIGHT
          jr nz,dd5
          jp mainloop

gameover: call redraw_all
          call status
          ld hl,msg_gameover
          call banner
          ld b,70
          call pause
          call hsinsert
          cp 0FFh
          jr z,go2
          push af
          call drawhs
          ld hl,newhandtext
          call printlist
          pop af
          ld b,a                      ; slot -> table entry and screen spot
          ld hl,hstab
          ld de,6
          ld c,a
          or a
          jr z,go1b
go1:      add hl,de
          djnz go1
go1b:     push hl
          ld a,c
          add a,4                     ; table rows start on screen row 4
          ld l,a
          ld h,0
          add hl,hl
          add hl,hl
          add hl,hl
          add hl,hl
          add hl,hl
          add hl,hl
          ld de,VIDEO+HSCOL+4
          add hl,de
          ex de,hl
          pop hl
          call getinit
          ld a,(dosflag)
          or a
          call nz,asksave
          call hiscorefx
go2:      ld a,2
          ld (apage),a
          jp attract

levelup:  call draw_ents
          call drawplayer
          ld hl,msg_cleared
          call banner
          ; bonus = 500 + 100 per percent over 75
          ld hl,500
          ld a,(pct)
          sub 75
          jr z,lu2
          jr c,lu2
          ld b,a
          ld de,100
lu1:      add hl,de
          djnz lu1
lu2:      ex de,hl
          call addscore
          call status
          call fillfx
          call fillfx
          ld b,60
          call pause
          ld hl,level
          ld a,(hl)
          cp 99
          jr z,lu3
          inc (hl)
lu3:      jp newlevel

; =====================================================================
;  Player
; =====================================================================
; readdir -> A = 0 none, 1 up, 2 down, 3 left, 4 right
readdir:  ld a,(KEYROW6)
          ld c,a
          ld a,1
          bit 3,c
          ret nz
          inc a
          bit 4,c
          ret nz
          inc a
          bit 5,c
          ret nz
          inc a
          bit 6,c
          ret nz
          xor a
          ret

; target: A = direction -> D,E = new position, A = cell there
target:   add a,a
          ld hl,dirtab
          add a,l
          ld l,a
          jr nc,tg1
          inc h
tg1:      ld a,(px)
          add a,(hl)
          ld d,a
          inc hl
          ld a,(py)
          add a,(hl)
          ld e,a
          jp getcell

pstep:    call readdir
          ld b,a
          ld a,(drawing)
          or a
          jr nz,ps_draw
          ; walking on own land
          ld a,b
          or a
          ret z
          call target
          cp LAND
          jr z,ps_move
          cp EMPTY
          ret nz
          ; step off the land: start a new fence
          ld a,b
          ld (pdir),a
          ld a,(px)
          ld (sx),a
          ld a,(py)
          ld (sy),a
          ld a,1
          ld (drawing),a
          xor a
          ld (fuse),a
          ld a,d
          ld (fsx),a
          ld a,e
          ld (fsy),a
          jr ps_trail
ps_move:  ld a,d
          ld (px),a
          ld a,e
          ld (py),a
          ret

ps_draw:  ld a,b                      ; out on the prairie: move only
          or a                        ; while a key is held; no key (or
          jp z,fusestep               ; reverse) means standing still,
          ld hl,opptab                ; and that burns the fuse
          ld a,(pdir)
          add a,l
          ld l,a
          jr nc,pd0
          inc h
pd0:      ld a,(hl)
          cp b
          jp z,fusestep
          ld a,b
          ld (pdir),a
          call target
          cp EMPTY
          jr z,ps_trail
          cp TRAIL
          jr nc,ps_die
          cp LAND
          ret nz
          ; back on land: fence closed
          ld a,d
          ld (px),a
          ld a,e
          ld (py),a
          xor a
          ld (drawing),a
          ld (fuse),a
          jp dofill
ps_die:   ld a,1
          ld (dead),a
          ret
ps_trail: xor a                        ; moving: restart the lighting delay
          ld (fdelay),a
          push de                     ; mark the cell we leave with the
          ld a,(px)                   ; direction taken, so the fuse can
          ld d,a                      ; follow the fence later
          ld a,(py)
          ld e,a
          call mapaddr
          ld a,(hl)
          cp TRAIL
          jr c,pt1
          ld a,(pdir)
          add a,TRAIL
          ld (hl),a
pt1:      pop de
          ld a,d
          ld (px),a
          ld a,e
          ld (py),a
          call mapaddr
          ld (hl),TRAIL
          ret

; ---------------------------------------------------------------------
;  The fuse: lit at the land cell the fence started from, it burns one
;  cell per frame along the fence while the player stands still.
fusestep: ld a,(fuse)
          or a
          jr nz,fs0
          ld hl,fdelay                ; not lit: count frames standing still
          inc (hl)
          ld a,(hl)
          cp FUSEDELAY
          ret c
          xor a
          ld (fticks),a
          inc a                       ; light it
          ld (fuse),a
          ld a,(sx)
          ld (fx),a
          ld a,(sy)
          ld (fy),a
          ret
fs0:      ld hl,fticks                ; lit: burn one cell every FUSERATE
          inc (hl)                    ; frames
          ld a,(hl)
          cp FUSERATE
          ret c
          ld (hl),0
          ld a,(fuse)
fs1:      dec a
          jr nz,fs2
          ld a,2                      ; off the land onto the fence
          ld (fuse),a
          ld a,(fsx)
          ld (fx),a
          ld a,(fsy)
          ld (fy),a
          jr fs3
fs2:      ld a,(fx)
          ld d,a
          ld a,(fy)
          ld e,a
          call mapaddr
          ld a,(hl)
          sub TRAIL
          jr z,fs4                    ; reached the newest cell: the player
          ret c
          add a,a
          ld hl,dirtab
          add a,l
          ld l,a
          jr nc,fs2a
          inc h
fs2a:     ld a,d
          add a,(hl)
          ld (fx),a
          inc hl
          ld a,e
          add a,(hl)
          ld (fy),a
fs3:      ld b,14                     ; crackle
          ld c,6
          call beep
          ld a,(fx)
          ld hl,px
          cp (hl)
          ret nz
          ld a,(fy)
          ld hl,py
          cp (hl)
          ret nz
fs4:      ld a,1
          ld (dead),a
          ret

erasefuse:
          ld a,(fuse)
          or a
          ret z
          ld a,(fx)
          ld d,a
          ld a,(fy)
          ld e,a
          jp drawcell

drawfuse: ld a,(fuse)
          or a
          ret z
          ld a,(fx)
          ld d,a
          ld a,(fy)
          ld e,a
          jp drawinv

eraseplayer:
          ld a,(px)
          ld d,a
          ld a,(py)
          ld e,a
          jp drawcell

drawplayer:
          ld a,(px)
          ld d,a
          ld a,(py)
          ld e,a
          ld a,(drawing)
          ld b,a
          ld a,(safe)
          or b
          jp z,drawinv                ; on land: steady dark dot
          ld a,(frame)
          and 2
          jp z,drawinv                ; out on the prairie: blink
          jp drawcell

; =====================================================================
;  Claiming: trail -> land, flood from every spark, rest -> land
; =====================================================================
dofill:   ld a,(nsea)                 ; fence cells already act as walls
          ld b,a
          ld ix,ents
df3:      push bc
          ld d,(ix+0)
          ld e,(ix+1)
          call flood
          ld bc,ESIZE
          add ix,bc
          pop bc
          djnz df3
          ; one pass over rows 2-47:  EMPTY,TRAIL -> LAND (counted)
          ;                            MARK -> EMPTY
          ld hl,MAP+256
          ld de,0
          ld c,23
          ld b,0
df4:      ld a,(hl)
          dec a
          jr z,df6                    ; LAND: unchanged
          cp MARK-1
          jr z,df5
          cp OUTSIDE-1
          jr z,df6
          ld (hl),LAND                ; was EMPTY or TRAIL
          inc de
          inc hl
          djnz df4
          dec c
          jr nz,df4
          jr df7
df5:      ld (hl),EMPTY
df6:      inc hl
          djnz df4
          dec c
          jr nz,df4
df7:
          ld hl,(claimed)
          add hl,de
          ld (claimed),hl
          call addscore
          call calcpct
          call redraw_all
          call status
          call fillfx
          ld hl,(claimed)
          ld de,TARGET
          or a
          sbc hl,de
          ret c
          ld a,1
          ld (lvldone),a
          ret

;  flood: scanline fill from D=x, E=y, marking EMPTY cells as MARK.
;  The work stack holds map addresses. The span loop runs in one of four
;  copies, Sab, where a/b say whether the cell above/below the previous
;  cell was open (so a new seed is pushed only at the start of each run).
;  In the loop HL = cell, DE = cell above, BC = cell below.
flood:    ld hl,FSTK
          ld (fsp),hl
          xor a
          ld (fovf),a
          call mapaddr
          ld d,h
          ld e,l
          call pushde
fl_loop:  ld hl,(fsp)
          ld a,l
          or a
          jr nz,fl_pop
          ld a,h
          cp FSTK/256
          jp z,fl_empty
fl_pop:   dec hl
          ld d,(hl)
          dec hl
          ld e,(hl)
          ld (fsp),hl
          ex de,hl
          ld a,(hl)
          or a
          jr nz,fl_loop
fl_left:  dec hl                      ; back up to the wall left of the run
          ld a,(hl)
          or a
          jr z,fl_left
          ld a,l
          xor 80h
          ld e,a
          ld c,a
          ld d,h
          ld b,h
          jp m,fl_up                  ; L was < 80h: above is in page H-1
          inc b                       ; L was >= 80h: below is in page H+1
          jp S00
fl_up:    dec d

S00:      inc hl
          inc de
          inc bc
          ld a,(hl)
          or a
          jp nz,fl_loop
          ld (hl),MARK
          ld a,(de)
          or a
          jr nz,S00a
          call pushde
          ld a,(bc)
          or a
          jp nz,S10
          call pushbc
          jp S11
S00a:     ld a,(bc)
          or a
          jp nz,S00
          call pushbc
          jp S01

S01:      inc hl
          inc de
          inc bc
          ld a,(hl)
          or a
          jp nz,fl_loop
          ld (hl),MARK
          ld a,(de)
          or a
          jr nz,S01a
          call pushde
          ld a,(bc)
          or a
          jp nz,S10
          jp S11
S01a:     ld a,(bc)
          or a
          jp nz,S00
          jp S01

S10:      inc hl
          inc de
          inc bc
          ld a,(hl)
          or a
          jp nz,fl_loop
          ld (hl),MARK
          ld a,(de)
          or a
          jr nz,S10a
          ld a,(bc)
          or a
          jp nz,S10
          call pushbc
          jp S11
S10a:     ld a,(bc)
          or a
          jp nz,S00
          call pushbc
          jp S01

S11:      inc hl
          inc de
          inc bc
          ld a,(hl)
          or a
          jp nz,fl_loop
          ld (hl),MARK
          ld a,(de)
          or a
          jr nz,S11a
          ld a,(bc)
          or a
          jp nz,S10
          jp S11
S11a:     ld a,(bc)
          or a
          jp nz,S00
          jp S01

; the work stack ran dry. If seeds were dropped because it was full,
; find open cells touching marked ones and carry on from those.
fl_empty: ld a,(fovf)
          or a
          ret z
          xor a
          ld (fovf),a
          ld hl,MAP+4*128
          ld bc,43*128
fr1:      ld a,(hl)
          or a
          jr nz,fr3
          dec hl                      ; left
          ld a,(hl)
          inc hl
          cp MARK
          jr z,fr2
          inc hl                      ; right
          ld a,(hl)
          dec hl
          cp MARK
          jr z,fr2
          push hl
          ld de,-128                  ; above
          add hl,de
          ld a,(hl)
          ld de,256                   ; below
          add hl,de
          cp MARK
          jr z,fr1a
          ld a,(hl)
fr1a:     pop hl
          cp MARK
          jr nz,fr3
fr2:      ld d,h
          ld e,l
          call pushde
fr3:      inc hl
          dec bc
          ld a,b
          or c
          jr nz,fr1
          jp fl_loop

pushde:   push hl
          ld hl,(fsp)
          ld a,l
          cp FSTKEND AND 0FFh
          jr z,pufull                 ; work stack full: drop, rescan later
          ld (hl),e
          inc hl
          ld (hl),d
          inc hl
          ld (fsp),hl
pu1:      pop hl
          ret

pushbc:   push hl
          ld hl,(fsp)
          ld a,l
          cp FSTKEND AND 0FFh
          jr z,pufull
          ld (hl),c
          inc hl
          ld (hl),b
          inc hl
          ld (fsp),hl
pu2:      pop hl
          ret
pufull:   ld a,1
          ld (fovf),a
          pop hl
          ret

; claimed*100/INTERIOR -> pct
calcpct:  xor a
          ld (tmpv+2),a
          ld hl,0
          ld de,(claimed)
          ld b,100
cp1:      add hl,de
          jr nc,cp2
          ld a,(tmpv+2)
          inc a
          ld (tmpv+2),a
cp2:      djnz cp1
          ld a,(tmpv+2)
          ld c,a
          ld de,INTERIOR
          ld b,0
cp3:      or a
          sbc hl,de
          ld a,c
          sbc a,0
          ld c,a
          jr c,cp4
          inc b
          jr cp3
cp4:      ld a,b
          ld (pct),a
          ret

; DE added to 24-bit score
addscore: ld hl,(score)
          add hl,de
          ld (score),hl
          ret nc
          ld hl,score+2
          inc (hl)
          ret

; =====================================================================
;  High scores on disk (only when started from CORRAL.CMD)
; =====================================================================
; call the DOS routine at IX on a roomy stack, interrupts on
dos:      ld (savesp),sp
          ld sp,DOSSTK
          ei
          call jpix
          di
          ld sp,(savesp)
          ret
jpix:     jp (ix)

; parse the file name, then open (IX = @OPEN) or create (IX = @INIT)
dosopen:  push ix
          ld hl,fname
          ld de,DOSFCB
          ld ix,@FSPEC
          call dos
          pop ix
          ret nz
          ld hl,DOSBUF
          ld de,DOSFCB
          ld b,0                      ; 256-byte records
          jr dos

; read or write (IX) one record, then close. Z if both worked.
dosrw:    ld hl,DOSBUF
          ld de,DOSFCB
          call dos
          push af
          ld de,DOSFCB
          ld ix,@CLOSE
          call dos
          pop bc
          ret nz
          push bc
          pop af
          ret

; load CORRAL/HI if it exists and carries our signature
hsload:   ld ix,@OPEN
          call dosopen
          ret nz
          ld ix,@READ
          call dosrw
          ret nz
          ld hl,DOSBUF
          ld de,hssig
          ld b,4
hl1:      ld a,(de)
          cp (hl)
          ret nz
          inc hl
          inc de
          djnz hl1
          ld de,hstab
          ld bc,30
          ldir
          ret

; save the table; on failure say so for a moment
hssave:   ld ix,@OPEN                 ; the file on the game disk first
          call dosopen
          jr z,hs1
          ld ix,@INIT                 ; none anywhere: make one
          call dosopen
          ret nz
hs1:          ld hl,hssig
          ld de,DOSBUF
          ld bc,4
          ldir
          ld hl,hstab
          ld bc,30
          ldir
          ld ix,@WRITE
          jp dosrw

; after the initials: ask Y/N, save on Y, say how it went
asksave:  ld hl,msg_ask
          call msg13
as1:      call scankey
          cp 'N'
          jr z,as2
          cp 'Y'
          jr nz,as1
          call hssave
          ld hl,msg_saved
          jr z,as3
          ld hl,msg_diskerr
as3:      call msg13
          ld b,60
          jp pause
as2:      ld hl,msg_diskerr+29        ; empty string: just clear the line
msg13:    push hl
          ld hl,VIDEO+13*64
          ld de,VIDEO+13*64+1
          ld bc,63
          ld (hl),' '
          ldir
          pop hl
          ld de,VIDEO+13*64+17
          jp prints

; =====================================================================
;  In-game keys: P pause, H help, S sound. Each acts once per press.
; =====================================================================
gamekeys: ld a,(3804h)                ; P = bit 0, S = bit 3
          and 9
          ld b,a
          ld a,(3802h)                ; H = bit 0 -> bit 1
          and 1
          rlca
          or b
          ld c,a
          ld a,(lastgk)
          cpl
          and c                       ; keys that have just gone down
          ld b,a
          ld a,c
          ld (lastgk),a
          bit 0,b
          jr nz,gk_pause
          bit 1,b
          jr nz,gk_help
          bit 3,b
          ret z
          ; S: toggle sound
          ld a,(sndmask)
          xor 3
          ld (sndmask),a
          ld hl,msg_sndoff
          jr z,gk_s1
          ld hl,msg_sndon
gk_s1:    call banner
          ld b,40
          ld c,30
          call beep
          ld b,20
          call pause
          jr gk_back

gk_pause: ld hl,msg_paused
          call banner
          call waitresume
          jr gk_back

gk_help:  call cls
          ld hl,howtext
          call printlist
          ld hl,msg_helpback
          ld de,VIDEO+15*64
          call prints
          call waitresume

gk_back:  call cls                    ; put the playfield back
          call redraw_all
          call status
          ret

; wait for all keys up, then for P, H or ENTER (BREAK quits), then up again
waitresume:
          call keysup
wr1:      call delay
          ld a,(KEYROW6)
          bit 2,a
          jp nz,title
          call scankey
          cp 13
          jr z,wr2
          cp 'P'
          jr z,wr2
          cp 'H'
          jr nz,wr1
wr2:      call keysup
          ret

keysup:   call delay
          call scankey
          or a
          jr nz,keysup
          xor a
          ld (lastgk),a
          ret

; =====================================================================
;  Enemies
; =====================================================================
initents: ld a,(level)
          inc a
          cp 7
          jr c,ie1
          ld a,6
ie1:      ld (nsea),a
          ld a,(level)
          srl a
          cp 3
          jr c,ie2
          ld a,2
ie2:      ld (nland),a
          ld ix,ents
          ld a,(nsea)
          ld b,a
ie3:      push bc
          call randx
          ld (ix+0),a
          call randy
          ld (ix+1),a
          call randd
          ld (ix+2),a
          call randd
          ld (ix+3),a
          ld (ix+4),0
          ld (ix+5),0
          ld de,ESIZE
          add ix,de
          pop bc
          djnz ie3
          ld a,(nland)
          or a
          jr z,ie5
          ld b,a
ie4:      push bc
          call randx
          ld (ix+0),a
          ld (ix+1),47
          call randd
          ld (ix+2),a
          ld (ix+3),-1
          ld (ix+4),1
          ld (ix+5),1
          ld de,ESIZE
          add ix,de
          pop bc
          djnz ie4
ie5:      ld a,(nsea)
          ld b,a
          ld a,(nland)
          add a,b
          ld (nent),a
          ret

erase_ents:
          ld a,(nent)
          ld b,a
          ld ix,ents
ee1:      push bc
          ld d,(ix+0)
          ld e,(ix+1)
          call redrawcell
          ld bc,ESIZE
          add ix,bc
          pop bc
          djnz ee1
          ret

draw_ents:
          ld a,(nent)
          ld b,a
          ld ix,ents
de1:      push bc
          ld d,(ix+0)
          ld e,(ix+1)
          ld a,(ix+4)
          or a
          jr nz,de2
          call drawinv                ; spark: a single dot
          jr de3
de2:      call plotaddr               ; rustler: a flickering character
          pop bc                      ; (HL = its character cell)
          push bc
          ld a,(frame)                ; each one out of step with the rest
          rrca
          add a,b
          and 3
          add a,sparkg AND 0FFh
          ld e,a
          ld d,sparkg/256
          ld a,(de)
          ld (hl),a
de3:      ld bc,ESIZE
          add ix,bc
          pop bc
          djnz de1
          ret

sparkg:   db '*','+','X','+'

; rebuild the whole character cell holding pixel D,E from the map
redrawcell:
          res 0,d
          ld h,ytab/256
          ld a,e
          or 80h
          ld l,a
rc0:      ld a,(hl)                   ; pixel mask 1 = top row of the cell
          dec a
          jr z,rc1
          dec l
          dec e
          jr rc0
rc1:      push de
          call mapaddr
          ld de,127
          ld bc,300h
rc2:      ld a,(hl)
          add a,0FFh
          rr c
          inc hl
          ld a,(hl)
          add a,0FFh
          rr c
          add hl,de
          djnz rc2
          pop de
          ld a,c
          rrca
          rrca
          or 80h
          push af
          call plotaddr
          pop af
          ld (hl),a
          ret

ents_step:
          ld a,(nent)
          ld b,a
          ld ix,ents
es1:      push bc
          call estep
          ld bc,ESIZE
          add ix,bc
          pop bc
          djnz es1
          ret

; one move for the entity at IX: diagonal bounce with an orthogonal
; fallback so it can follow one-pixel-wide corridors
estep:    call probe3
          ld a,c
          or a
          jr z,emdiag
          and 3
          jr nz,es_f
          ld a,3                      ; only the corner is blocked
es_f:     ld (eflip),a
          bit 0,a
          jr z,es_f1
          ld a,(ix+2)
          neg
          ld (ix+2),a
es_f1:    ld a,(eflip)
          bit 1,a
          jr z,es_f2
          ld a,(ix+3)
          neg
          ld (ix+3),a
es_f2:    call probe3
          ld a,c
          or a
          jr z,emdiag
          ; diagonal impossible: slide along one axis. Keep going the
          ; way we were sliding unless that way was just blocked.
          ld a,(eflip)
          ld b,a
          ld a,(ix+5)
          cp 1
          jr z,es_lh
          cp 2
          jr z,es_lv
          bit 0,b
          jr nz,es_vf
          jr es_hf
es_lh:    bit 0,b
          jr nz,es_vf
          jr es_hf
es_lv:    bit 1,b
          jr z,es_vf
es_hf:    call tryh
          jr z,emoveh
          call tryv
          jr z,emovev
          ret
es_vf:    call tryv
          jr z,emovev
          call tryh
          jr z,emoveh
          ret
emoveh:   ld (ix+5),1
          jr emove
emovev:   ld (ix+5),2
          jr emove
emdiag:   ld a,(ix+0)
          add a,(ix+2)
          ld d,a
          ld a,(ix+1)
          add a,(ix+3)
          ld e,a
          ld (ix+5),0
emove:    ld (ix+0),d
          ld (ix+1),e
          ret

tryh:     ld a,(ix+0)
          add a,(ix+2)
          ld d,a
          ld e,(ix+1)
          jp efree
tryv:     ld d,(ix+0)
          ld a,(ix+1)
          add a,(ix+3)
          ld e,a
          jp efree

; C = blocked bits: 0 horizontal, 1 vertical, 2 diagonal
probe3:   ld c,0
          call tryh
          jr z,p31
          set 0,c
p31:      call tryv
          jr z,p32
          set 1,c
p32:      ld a,(ix+0)
          add a,(ix+2)
          ld d,a
          ld a,(ix+1)
          add a,(ix+3)
          ld e,a
          call efree
          ret z
          set 2,c
          ret

; Z if cell D,E is passable for entity IX. A spark that touches
; fence sets the dead flag.
efree:    call getcell
          ld b,a
          ld a,(ix+4)
          or a
          ld a,b
          jr nz,ef_land
          cp TRAIL
          jr c,ef_sea
          ld a,1
          ld (dead),a
          ld a,b
ef_sea:   cp EMPTY
          ret
ef_land:  cp LAND
          ret

postcheck:
          ld a,(nent)
          ld b,a
          ld ix,ents
pc1:      ld d,(ix+0)
          ld e,(ix+1)
          ld a,(ix+4)
          or a
          jr nz,pc_land
          call getcell
          cp TRAIL
          jr c,pc_next
          jr pc_dead
pc_land:  ld a,(safe)
          or a
          jr nz,pc_next
          ld a,(px)
          sub d
          inc a
          cp 3
          jr nc,pc_next
          ld a,(py)
          sub e
          inc a
          cp 3
          jr nc,pc_next
pc_dead:  ld a,1
          ld (dead),a
pc_next:  ld de,ESIZE
          add ix,de
          djnz pc1
          ld a,(safe)
          or a
          ret z
          dec a
          ld (safe),a
          ret

; =====================================================================
;  Map and screen
; =====================================================================
initmap:  ld hl,MAP+256               ; row 2 only: rows 0-1 hold the stacks
          ld bc,128
          ld a,OUTSIDE
          call fill
          ld hl,MAP+384
          ld bc,45*128
          xor a
          call fill
          ld hl,MAP+3*128
          ld bc,128
          ld a,LAND
          call fill
          ld hl,MAP+47*128
          ld bc,128
          ld a,LAND
          call fill
          ld hl,MAP+3*128
          ld de,127
          ld b,45
im1:      ld (hl),LAND
          add hl,de
          ld (hl),LAND
          inc hl
          djnz im1
          ret

; HL=dest BC=count(>=2) A=value
fill:     ld (hl),a
          ld d,h
          ld e,l
          inc de
          dec bc
          ldir
          ret

; D=x E=y -> HL = map address (A destroyed)
mapaddr:  ld a,e
          and 1
          rrca
          or d
          ld l,a
          ld a,e
          srl a
          add a,MAP/256
          ld h,a
          ret

; D=x E=y -> A = cell, OUTSIDE when off the map
getcell:  ld a,d
          cp 128
          jr nc,gc_out
          ld a,e
          cp 48
          jr nc,gc_out
          call mapaddr
          ld a,(hl)
          ret
gc_out:   ld a,OUTSIDE
          ret

; D=x E=y -> HL = video byte, A = pixel mask  (BC destroyed)
plotaddr: ld h,ytab/256
          ld l,e
          ld c,(hl)
          set 6,l
          ld b,(hl)
          res 6,l
          set 7,l
          ld a,(hl)
          bit 0,d
          jr z,pa1
          rlca
pa1:      ld h,b
          ld b,a
          ld a,d
          srl a
          add a,c
          ld l,a
          ld a,b
          ret

pset:     call plotaddr
          bit 7,(hl)                  ; a spark glyph sits here
          ret z
          or (hl)
          ld (hl),a
          ret

preset:   call plotaddr
          bit 7,(hl)
          ret z
          cpl
          and (hl)
          ld (hl),a
          ret

; draw the map's own colour at D,E (land and fence lit)
drawcell: call mapaddr
          ld a,(hl)
          cp LAND
          jp z,pset
          cp TRAIL
          jp nc,pset
          jp preset

; draw the inverse of the map colour at D,E (used for sprites)
drawinv:  call mapaddr
          ld a,(hl)
          cp LAND
          jp z,preset
          cp TRAIL
          jp nc,preset
          jp pset

; rebuild video rows 1-15 from the map
redraw_all:
          ld de,VIDEO+64
          ld ix,MAP+4*128
          ld iy,MAP+5*128
          ld b,15
ra_row:   push bc
          ld b,64
ra_col:   ld c,0
          ld a,(ix-128)
          add a,0FFh
          rr c
          ld a,(ix-127)
          add a,0FFh
          rr c
          ld a,(ix+0)
          add a,0FFh
          rr c
          ld a,(ix+1)
          add a,0FFh
          rr c
          ld a,(iy+0)
          add a,0FFh
          rr c
          ld a,(iy+1)
          add a,0FFh
          rr c
          ld a,c
          rrca
          rrca
          or 80h
          ld (de),a
          inc de
          inc ix
          inc ix
          inc iy
          inc iy
          djnz ra_col
          ld bc,256
          add ix,bc
          add iy,bc
          pop bc
          djnz ra_row
          ret

cls:      ld hl,VIDEO
          ld bc,1024
          ld a,80h
          jp fill

; HL = zero-terminated string, DE = screen address
prints:   ld a,(hl)                   ; 01-1F in a string = that many spaces
          or a
          ret z
          inc hl
          cp 20h
          jr c,ps2
          ld (de),a
          inc de
          jr prints
ps2:      ld b,a
          ld a,' '
ps3:      ld (de),a
          inc de
          djnz ps3
          jr prints

; list of: dw address, string, 0 ... terminated by dw 0
printlist:
          ld e,(hl)
          inc hl
          ld d,(hl)
          inc hl
          ld a,d
          or e
          ret z
          call prints
          inc hl
          jr printlist

; A (0-99) -> two digits at DE
print2:   ld b,'0'-1
p21:      inc b
          sub 10
          jr nc,p21
          add a,'0'+10
          ld c,a
          ld a,b
          ld (de),a
          inc de
          ld a,c
          ld (de),a
          inc de
          ret

; 24-bit score as 7 digits at DE
printscore:
          ld hl,score
; 24-bit number at (HL) as 7 digits at DE
printn24: ld a,(hl)
          ld (tmpv),a
          inc hl
          ld a,(hl)
          ld (tmpv+1),a
          inc hl
          ld a,(hl)
          ld (tmpv+2),a
          ld iy,pow10
          ld b,7
psd:      ld c,'0'
psl:      ld hl,(tmpv)
          ld a,(tmpv+2)
          push de
          ld e,(iy+0)
          ld d,(iy+1)
          or a
          sbc hl,de
          sbc a,(iy+2)
          pop de
          jr c,psn
          ld (tmpv),hl
          ld (tmpv+2),a
          inc c
          jr psl
psn:      ld a,c
          ld (de),a
          inc de
          inc iy
          inc iy
          inc iy
          djnz psd
          ret

status:   ld hl,stattext
          ld de,VIDEO
          call prints
          ld de,STAT_SCORE
          call printscore
          ld a,(level)
          ld de,STAT_LEVEL
          call print2
          ld a,(lives)
          ld de,STAT_LIVES
          call print2
          ld a,(pct)
          ld de,STAT_PCT
          jp print2

; HL = 20-char message, shown in a box mid-screen
banner:   push hl
          ld hl,VIDEO+6*64+21
          ld bc,22
          ld a,80h
          call fill
          ld hl,VIDEO+8*64+21
          ld bc,22
          ld a,80h
          call fill
          ld a,80h
          ld (VIDEO+7*64+21),a
          ld (VIDEO+7*64+42),a
          pop hl
          ld de,VIDEO+7*64+22
          jp prints

; =====================================================================
;  Timing, input, sound, random numbers
; =====================================================================
delay:    ld bc,FRAMEDLY
dl1:      dec bc
          ld a,b
          or c
          jr nz,dl1
          ret

; B = frames
pause:    push bc
          call delay
          pop bc
          djnz pause
          ret

; wait up to BC frames for ENTER, stirring the random seed.
; NZ if ENTER was pressed, Z on timeout.
waitt:    push bc
          call delay
          call rand
          pop bc
          ld a,(KEYROW6)
          and 1
          ret nz
          dec bc
          ld a,b
          or c
          jr nz,waitt
          ret

; keyboard -> A: 'A'-'Z', 13 = ENTER, 8 = LEFT arrow, 0 = nothing
scankey:  ld hl,3801h
          ld c,'@'
          ld b,4
sk1:      ld a,(hl)
          or a
          jr nz,sk3
          ld a,c
          add a,8
          ld c,a
          sla l
          djnz sk1
          ld a,(KEYROW6)
          bit 0,a
          ld a,13
          ret nz
          ld a,(KEYROW6)
          bit 5,a
          ld a,8
          ret nz
          xor a
          ret
sk3:      rra
          jr c,sk4
          inc c
          jr sk3
sk4:      ld a,c
          cp 'A'
          jr c,sk5
          cp 'Z'+1
          ret c
sk5:      xor a
          ret

; unpack run-length data at HL to DE:  00 n v = n copies of v, 00 00 = end
unrle:    ld a,(hl)
          inc hl
          or a
          jr z,ur2
          cp 20h
          jr c,ur4
          ld (de),a
          inc de
          jr unrle
ur4:      ld b,a                      ; 01-1F: a run of blank cells
          ld a,80h
          jr ur3
ur2:      ld a,(hl)
          inc hl
          or a
          ret z
          ld b,a
          ld a,(hl)
          inc hl
ur3:      ld (de),a
          inc de
          djnz ur3
          jr unrle

; =====================================================================
;  High scores: five entries of 3 initials + 24-bit score
; =====================================================================
drawhs:   call cls
          ld hl,hstext
          call printlist
          ld ix,hstab
          ld de,VIDEO+4*64+HSCOL
          ld b,5
          ld c,'1'
dh1:      push bc
          push de
          ld a,c
          ld (de),a
          inc de
          ld a,'.'
          ld (de),a
          inc de
          inc de
          inc de
          ld a,(ix+0)
          ld (de),a
          inc de
          ld a,(ix+1)
          ld (de),a
          inc de
          ld a,(ix+2)
          ld (de),a
          inc de
          inc de
          inc de
          inc de
          push ix
          pop hl
          inc hl
          inc hl
          inc hl
          call printn24
          pop de
          ld hl,64
          add hl,de
          ex de,hl
          ld bc,6
          add ix,bc
          pop bc
          inc c
          djnz dh1
          ret

; find where the current score ranks; make room for it.
; A = slot 0-4 (initials blanked, score filled in) or 0FFh
hsinsert: ld ix,hstab
          ld b,0
hi1:      ld hl,score
          ld a,(ix+3)
          sub (hl)
          inc hl
          ld a,(ix+4)
          sbc a,(hl)
          inc hl
          ld a,(ix+5)
          sbc a,(hl)
          jr c,hi2                    ; this entry is lower than our score
          ld de,6
          add ix,de
          inc b
          ld a,b
          cp 5
          jr nz,hi1
          ld a,0FFh
          ret
hi2:      ld a,b
          ld (hsslot),a
          cp 4
          jr z,hi3
          ld a,4                      ; shift the lower entries down one
          sub b
          ld c,a
          add a,a
          add a,c
          add a,a
          ld c,a
          ld b,0
          ld hl,hstab+23
          ld de,hstab+29
          lddr
hi3:      ld a,' '
          ld (ix+0),a
          ld (ix+1),a
          ld (ix+2),a
          ld a,(score)
          ld (ix+3),a
          ld a,(score+1)
          ld (ix+4),a
          ld a,(score+2)
          ld (ix+5),a
          ld a,(hsslot)
          ret

; type up to three initials into (HL), echoing at screen address DE.
; LEFT arrow erases, ENTER finishes.
getinit:  ld (giptr),hl
          ld (giscr),de
          xor a
          ld (gipos),a
          ld a,0FFh                   ; ignore keys already held down
          ld (gilast),a
gi_loop:  call delay
          ld hl,frame
          inc (hl)
          ld a,(gipos)                ; blinking cursor
          cp 3
          jr nc,gi_k
          ld hl,(giscr)
          add a,l
          ld l,a
          ld a,(frame)
          and 8
          ld a,'_'
          jr z,gi_c
          ld a,' '
gi_c:     ld (hl),a
gi_k:     call scankey
          ld hl,gilast
          cp (hl)
          jr z,gi_loop
          ld (hl),a
          or a
          jr z,gi_loop
          cp 13
          jr z,gi_done
          cp 8
          jr z,gi_bs
          ld c,a
          ld a,(gipos)
          cp 3
          jr nc,gi_loop
          call gi_put
          ld a,(gipos)
          inc a
          ld (gipos),a
          ld b,40
          ld c,20
          call beep
          jr gi_loop
gi_bs:    ld a,(gipos)
          or a
          jr z,gi_loop
          ld c,' '
          cp 3
          call c,gi_put               ; clear the cursor
          ld a,(gipos)
          dec a
          ld (gipos),a
          call gi_put
          jr gi_loop
gi_done:  ld a,(gipos)
          cp 3
          ret nc
          ld c,' '
; put C at position A of the initials and on screen
gi_put:   ld e,a
          ld d,0
          ld hl,(giptr)
          add hl,de
          ld (hl),c
          ld hl,(giscr)
          add hl,de
          ld (hl),c
          ret

hiscorefx:
          ld b,6
hf1:      push bc
          ld a,b
          add a,a
          add a,a
          add a,a
          add a,30
          ld b,a
          ld c,40
          call beep
          pop bc
          djnz hf1
          ret

; square wave on the cassette port: B = half period, C = half cycles
beep:     push de
          ld a,(sndmask)              ; 3 = sound on, 0 = off (same timing)
          ld e,a
          ld a,1
bp1:      push af
          and e
          out (0FFh),a
          pop af
          push bc
bp2:      djnz bp2
          pop bc
          xor 3
          dec c
          jr nz,bp1
          xor a
          out (0FFh),a
          pop de
          ret

fillfx:   ld b,90
ff1:      push bc
          ld c,24
          call beep
          pop bc
          ld a,b
          sub 10
          ld b,a
          cp 20
          jr nc,ff1
          ret

startfx:  ld b,120
          ld c,80
          call beep
          ld b,80
          ld c,120
          jp beep

; xorshift16 -> A (and HL)
rand:     ld hl,(seed)
          ld a,h
          rra
          ld a,l
          rra
          xor h
          ld h,a
          ld a,l
          rra
          ld a,h
          rra
          xor l
          ld l,a
          xor h
          ld h,a
          ld (seed),hl
          ret

randx:    call rand
          and 127
          cp 100
          jr nc,randx
          add a,14
          ret
randy:    call rand
          and 31
          add a,10
          ret
randd:    call rand
          and 1
          ret nz
          ld a,-1
          ret

; =====================================================================
;  Data
; =====================================================================
dirtab:   db 0,0, 0,-1, 0,1, -1,0, 1,0
opptab:   db 0,2,1,4,3

pow10:    db 40h,42h,0Fh              ; 1000000
          db 0A0h,86h,01h             ; 100000
          db 10h,27h,00h              ; 10000
          db 0E8h,03h,00h             ; 1000
          db 64h,00h,00h              ; 100
          db 0Ah,00h,00h              ; 10
          db 01h,00h,00h              ; 1

          include "strings.inc"

splash:
          include "splash.inc"

; =====================================================================
;  Variables
; =====================================================================
seed:     dw 1
lives:    db 0
level:    db 0
px:       db 0
py:       db 0
pdir:     db 0
drawing:  db 0
sx:       db 0
sy:       db 0
dead:     db 0
lvldone:  db 0
safe:     db 0
frame:    db 0
pct:      db 0
nent:     db 0
nsea:     db 0
nland:    db 0
sndmask:  db 3                        ; 3 sound on, 0 off
fuse:     db 0                        ; 0 out, 1 at the start cell, 2 on fence
fx:       db 0
fy:       db 0
fsx:      db 0                        ; first fence cell
fsy:      db 0
codeend:

          end start
