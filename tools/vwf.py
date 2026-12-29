"""Variable-width English text for AbalaBurn: code, font and patch list for SLPS_012.80.

The game draws every string as 16x16 kanji tiles.  The hooks keep all of its drawing loops and
only change where tiles come from: an ASCII line is laid out proportionally into a 1bpp line
bitmap, cut into 16 px tiles, and the loops get a dummy string with one 2-byte unit per tile.

 Menus/help (0x80122BC8, 0x80122F38): layout happens on entry; the tile uploader (0x80122664)
   asks 0x8012221C for each glyph, which now cuts the tile out of the line bitmap.
 Cutscenes (0x801084C8 roll, 0x8010876C subtitles, 0x80108B20 hi-res roll): the 'load every kanji
   of the scene' loader is replaced by a ring of tiles in the same VRAM area.  Lines are rendered
   when first needed, one or two ahead, from a staging buffer that is reused only after two
   vertical blanks, so no GPU stall is added in the middle of a scene.
 String syntax: ASCII, 60 = music note, 08-0F = button icons, 7F + 3 bytes (80|7 bits) = address
   of the real text (used where the game copies strings through a 26-byte buffer).
"""
import struct
from masm import assemble
import font

BASE = 0x800ECC78
STAGE = 0x801FDB6C          # 16 tiles x 128 bytes; cutscenes only (starts after overlay 2619's variable at 0x801FDB64)
FONTA = STAGE + 16*128      # 0x801FE36C, 95 glyphs x (advance + 11 rows), ends below the stack limit 0x801FE800
STACK_LIMIT = 0x801FE800
STUB = 0x801BF100           # in the file image of the BSS (zero), wiped after use by the boot code
PAYLOAD = 0x801BF180
BLOCK_A, SIZE_A = 0x801227A8, 0x420      # unused drawing routine
BLOCK_B, SIZE_B = 0x801081AC, 0x31C      # old kanji loader
BLOCK_E, SIZE_E = 0x80121578, 0x228      # unused primitive routine (680 bytes; the rest holds strings)
VARS = 0x801C2FF8           # old kanji code table, 0x304 bytes of BSS
SYM = dict(LINE=VARS, DUMMY=VARS+480, CACHE=VARS+528, V_MODE=VARS+656, V_BASE=VARS+660, V_CAP=VARS+664,
           V_RING=VARS+668, V_LAST=VARS+672, V_DBL=VARS+676, V_N=VARS+680, STAGE=STAGE, FONTA=FONTA, TABLE=0x8019CAD0,
           SCRIPT=0x801C2FE8, ROLLFLAG=0x801A4DB4, VSYNC=0x80190E9C, DRAWSYNC=0x8018A8E8,
           LOADIMAGE=0x8018AB94, PAYLOAD=PAYLOAD)
FROWS = 11

SRC_A = r"""
; layout(a0 string, a1 align 0 left/1 right/2 centre, +4 = 15-column tiles) -> v0 tiles; fills LINE and DUMMY
layout:
 la $t9, LINE
 srl $t0, $a1, 2
 sw $t0, 676($t9)
 andi $a1, $a1, 3
 la $t8, FONTA
 addiu $t0, $t9, 480
 move $t1, $t9
lclr:
 sw $zero, 0($t1)
 sw $zero, 4($t1)
 addiu $t1, $t1, 8
 bne $t1, $t0, lclr
 nop
 lbu $t0, 0($a0)
 li $t1, 0x7f
 bne $t0, $t1, lnoref
 lbu $t0, 1($a0)
 lbu $t1, 2($a0)
 lbu $t2, 3($a0)
 andi $t0, $t0, 0x7f
 andi $t1, $t1, 0x7f
 andi $t2, $t2, 0x7f
 sll $t0, $t0, 14
 sll $t1, $t1, 7
 or $t0, $t0, $t1
 or $t0, $t0, $t2
 lui $t1, 0x8000
 or $a0, $t0, $t1
lnoref:
 move $a2, $zero
 la $a3, DUMMY
lseg:
 lbu $t0, 0($a0)
 li $v1, 20
 beqz $t0, ldone
 addiu $t1, $t0, -8
 beq $a2, $v1, ldone
 sltiu $t1, $t1, 8
 beqz $t1, ltext
 li $t1, 0x20
 sb $t0, 0($a3)
 sb $t1, 1($a3)
 addiu $a3, $a3, 2
 addiu $a2, $a2, 1
 j lseg
 addiu $a0, $a0, 1
ltext:
 move $t3, $a0
 li $t2, -1
lmeas:
 lbu $t0, 0($t3)
 nop
 addiu $t1, $t0, -0x20
 sltiu $t4, $t1, 95
 beqz $t4, lmeasd
 sll $t4, $t1, 3
 sll $t5, $t1, 2
 addu $t4, $t4, $t5
 addu $t4, $t4, $t8
 lbu $t5, 0($t4)
 addiu $t3, $t3, 1
 j lmeas
 addu $t2, $t2, $t5
lmeasd:
 j place
 lw $v0, 676($t9)
placed:
 li $t0, 0x20
lunit:
 sb $t0, 0($a3)
 sb $t0, 1($a3)
 addiu $t4, $t4, -1
 bgtz $t4, lunit
 addiu $a3, $a3, 2
ldraw:
 beq $a0, $t3, lseg
 slti $t0, $t6, 312
 lbu $t1, 0($a0)
 addiu $a0, $a0, 1
 addiu $t1, $t1, -0x20
 sll $t4, $t1, 3
 sll $t5, $t1, 2
 addu $t4, $t4, $t5
 beqz $t0, ldraw
 addu $t4, $t4, $t8
 lbu $t2, 0($t4)
 andi $t7, $t6, 7
 srl $t5, $t6, 3
 addu $t5, $t5, $t9
 addu $t6, $t6, $t2
 addiu $t4, $t4, 1
 li $t1, 11
lrow:
 lbu $v0, 0($t4)
 lbu $t0, 0($t5)
 sll $v0, $v0, 8
 srlv $v0, $v0, $t7
 srl $t2, $v0, 8
 or $t0, $t0, $t2
 sb $t0, 0($t5)
 lbu $t0, 1($t5)
 addiu $t4, $t4, 1
 or $t0, $t0, $v0
 sb $t0, 1($t5)
 addiu $t1, $t1, -1
 bgtz $t1, lrow
 addiu $t5, $t5, 40
 j ldraw
 nop
ldone:
 sb $zero, 0($a3)
 sb $zero, 1($a3)
 jr $ra
 move $v0, $a2

; entry hooks of the two string drawers
b3hook:
 b bhook
 li $t9, 1
b2hook:
 move $t9, $zero
bhook:
 addiu $sp, $sp, -0x28
 sw $ra, 0x24($sp)
 sw $t9, 0x20($sp)
 sw $a1, 0x14($sp)
 sw $a2, 0x18($sp)
 sw $a3, 0x1c($sp)
 jal prep
 lw $a1, 0x38($sp)
 move $a0, $v0
 lw $t9, 0x20($sp)
 addiu $v1, $v1, -1
 sll $t0, $v1, 4
 beqz $t9, bstep
 sll $t1, $v1, 1
 sll $t0, $t0, 1
 subu $t0, $t0, $t1
bstep:
 lw $a1, 0x14($sp)
 lw $ra, 0x24($sp)
 addu $t0, $t0, $a1
 andi $t0, $t0, 0xffff
 srl $a1, $a1, 16
 sll $a1, $a1, 16
 or $a1, $a1, $t0
 lw $a2, 0x18($sp)
 lw $a3, 0x1c($sp)
 bnez $t9, bdbl
 addiu $sp, $sp, 0x28
 addiu $sp, $sp, -0x70
 j 0x80122bd0
 lw $v0, 0x84($sp)
bdbl:
 addiu $sp, $sp, -0x98
 j 0x80122f40
 sw $s0, 0x70($sp)

; inside 0x8012221C after its prologue: a0 = string position, s0 = output
glyph:
 lbu $v0, 0($a0)
 la $t0, DUMMY
 sltiu $t1, $v0, 0x80
 beqz $t1, gkanji
 lbu $v1, 1($a0)
 lw $t1, 152($t0)
 subu $t0, $a0, $t0
 srl $t0, $t0, 1
 subu $a0, $t1, $t0
 addiu $a0, $a0, -1
 jal expand
 move $a1, $s0
 j 0x80122318
 nop
gkanji:
 j 0x8012225c
 sll $v0, $v0, 8
"""

SRC_E = r"""
; prep(a0 string, a1 flags, t9 double) -> v0 string for the drawing loop, v1 tiles.
; The tiles are listed last first: the loops then run from right to left, so that the drop shadow of a tile,
; which is painted after the tile added next, never covers the first column of its right neighbour.
prep:
 lbu $t0, 0($a0)
 addiu $sp, $sp, -0x18
 sw $ra, 0x10($sp)
 sltiu $t1, $t0, 0x80
 beqz $t1, pkanji
 srl $a1, $a1, 16
 andi $a1, $a1, 3
 sll $t9, $t9, 2
 jal layout
 or $a1, $a1, $t9
 b prev
 move $v1, $v0
pkanji:
 la $t1, DUMMY
 move $v1, $zero
pcopy:
 lbu $t0, 0($a0)
 lbu $t2, 1($a0)
 beqz $t0, prev
 slti $t3, $v1, 20
 beqz $t3, prev
 sb $t0, 0($t1)
 sb $t2, 1($t1)
 sb $zero, 2($t1)
 addiu $t1, $t1, 2
 addiu $a0, $a0, 2
 b pcopy
 addiu $v1, $v1, 1
prev:
 la $v0, DUMMY
 sw $v1, 152($v0)
 sll $t1, $v1, 1
 addu $t1, $t1, $v0
 sb $zero, 0($t1)
 addiu $t1, $t1, -2
 move $t0, $v0
pswap:
 sltu $t2, $t0, $t1
 beqz $t2, pdone
 lhu $t3, 0($t0)
 lhu $t4, 0($t1)
 sh $t3, 0($t1)
 sh $t4, 0($t0)
 addiu $t0, $t0, 2
 b pswap
 addiu $t1, $t1, -2
pdone:
 lw $ra, 0x10($sp)
 nop
 jr $ra
 addiu $sp, $sp, 0x18

; expand(a0 tile, a1 out): cut one 16x16 4bpp tile out of LINE (15 columns + a blank one when V_DBL is set)
expand:
 la $t0, LINE
 lw $t7, 676($t0)
 sll $t1, $a0, 4
 beqz $t7, ecut
 li $t8, 0xffff
 subu $t1, $t1, $a0
 li $t8, 0xfffe
ecut:
 andi $t6, $t1, 7
 srl $t1, $t1, 3
 addu $t0, $t0, $t1
 la $t2, TABLE
 sw $zero, 0($a1)
 sw $zero, 4($a1)
 sw $zero, 8($a1)
 sw $zero, 12($a1)
 li $t3, 11
 addiu $t4, $a1, 16
erow:
 lbu $v0, 0($t0)
 lbu $v1, 1($t0)
 lbu $t5, 2($t0)
 sll $v0, $v0, 16
 sll $v1, $v1, 8
 or $v0, $v0, $v1
 or $v0, $v0, $t5
 sllv $v0, $v0, $t6
 srl $v0, $v0, 8
 and $v0, $v0, $t8
 andi $v1, $v0, 0xff
 srl $v0, $v0, 8
 sll $v0, $v0, 2
 sll $v1, $v1, 2
 addu $v0, $v0, $t2
 addu $v1, $v1, $t2
 lw $v0, 0($v0)
 lw $v1, 0($v1)
 sw $v0, 0($t4)
 sw $v1, 4($t4)
 addiu $t0, $t0, 40
 addiu $t3, $t3, -1
 bgtz $t3, erow
 addiu $t4, $t4, 8
 sw $zero, 0($t4)
 sw $zero, 4($t4)
 sw $zero, 8($t4)
 sw $zero, 12($t4)
 sw $zero, 16($t4)
 jr $ra
 sw $zero, 20($t4)
; part of layout: t2 = width, t3 = end of the text segment, v0 = V_DBL -> t4 tiles, t6 first pixel, a2 tiles so far
place:
 beq $t3, $a0, ldone
 addiu $t4, $t2, 15
 beqz $v0, pl16
 li $t5, 0x1112
 addiu $t4, $t4, -1
 multu $t4, $t5
 mflo $t4
 b plfit
 srl $t4, $t4, 16
pl16:
 srl $t4, $t4, 4
plfit:
 subu $v0, $zero, $v0
 subu $t5, $v1, $a2
 slt $t6, $t5, $t4
 beqz $t6, lfit
 nop
 move $t4, $t5
lfit:
 beqz $a1, loff
 move $t5, $zero
 sll $t5, $t4, 4
 and $t0, $t4, $v0
 subu $t5, $t5, $t0
 subu $t5, $t5, $t2
 bgez $t5, lpos
 li $t0, 2
 move $t5, $zero
lpos:
 bne $a1, $t0, loff
 nop
 srl $t5, $t5, 1
loff:
 sll $t6, $a2, 4
 and $t0, $a2, $v0
 subu $t6, $t6, $t0
 addu $t6, $t6, $t5
 j placed
 addu $a2, $a2, $t4
"""

SRC_B = r"""
; render(a0 row): lay the row out, put its tiles in the ring and upload them
render:
 addiu $sp, $sp, -0x38
 sw $ra, 0x34($sp)
 sw $s0, 0x30($sp)
 sw $s1, 0x2c($sp)
 sw $s2, 0x28($sp)
 sw $s3, 0x24($sp)
 move $s0, $a0
 jal VSYNC
 li $a0, -1
 la $s3, V_MODE
 lw $t0, 16($s3)
 sw $v0, 16($s3)
 subu $t0, $v0, $t0
 sltiu $t0, $t0, 2
 beqz $t0, rfree
 nop
 jal DRAWSYNC
 move $a0, $zero
rfree:
 lui $t0, %hi(SCRIPT)
 lw $t0, %lo(SCRIPT)($t0)
 sll $t1, $s0, 2
 addu $t1, $t1, $t0
 lw $a0, 0($t1)
 lui $a1, %hi(ROLLFLAG)
 lw $a1, %lo(ROLLFLAG)($a1)
 addu $a0, $a0, $t0
 jal layout
 sll $a1, $a1, 1
 slti $t0, $v0, 17
 bnez $t0, rcount
 move $s2, $v0
 li $s2, 16
rcount:
 andi $t0, $s0, 31
 sll $t0, $t0, 2
 la $t1, CACHE
 addu $t0, $t0, $t1
 lw $t1, 12($s3)
 lw $t2, 8($s3)
 lw $t4, 0($s3)
 sb $s0, 0($t0)
 sb $t1, 1($t0)
 sb $s2, 2($t0)
 addu $s2, $s2, $t4
 addu $t3, $t1, $s2
 slt $t4, $t3, $t2
 bnez $t4, rring
 move $s0, $t1
 subu $t3, $t3, $t2
rring:
 sw $t3, 12($s3)
 li $t0, 4
 sh $t0, 0x14($sp)
 li $t0, 16
 sh $t0, 0x16($sp)
 move $s1, $zero
rtile:
 beq $s1, $s2, rdone
 sll $t0, $s1, 7
 la $a1, STAGE
 addu $a1, $a1, $t0
 sw $a1, 0x18($sp)
 jal expand
 move $a0, $s1
 lw $t2, 8($s3)
 addu $t0, $s0, $s1
 slt $t1, $t0, $t2
 bnez $t1, rnowrap
 lw $t3, 4($s3)
 subu $t0, $t0, $t2
rnowrap:
 lw $t4, 0($s3)
 jal slot
 addu $t5, $t0, $t3
 move $t0, $t5
 andi $t5, $t0, 15
 sll $t5, $t5, 2
 srl $t6, $t0, 4
 sll $t6, $t6, 4
 bnez $t4, rhires
 slti $t7, $t0, 0x80
 addiu $t5, $t5, 0x380
 beqz $t7, rput
 addiu $t6, $t6, 0x80
 addiu $t5, $t5, 0x40
 b rput
 addiu $t6, $t6, 0x100
rhires:
 addiu $t5, $t5, 0x2c0
 addiu $t6, $t6, 0x60
rput:
 sh $t5, 0x10($sp)
 sh $t6, 0x12($sp)
 lw $a1, 0x18($sp)
 jal LOADIMAGE
 addiu $a0, $sp, 0x10
 j rtile
 addiu $s1, $s1, 1
rdone:
 lw $ra, 0x34($sp)
 lw $s0, 0x30($sp)
 lw $s1, 0x2c($sp)
 lw $s2, 0x28($sp)
 lw $s3, 0x24($sp)
 jr $ra
 addiu $sp, $sp, 0x38

; ensure(a0 row) -> v0 dummy string, v1 its length
ensure:
 addiu $sp, $sp, -0x28
 sw $ra, 0x24($sp)
 sw $s0, 0x20($sp)
 sw $s1, 0x1c($sp)
 sw $s2, 0x18($sp)
 move $s0, $a0
 andi $t0, $a0, 31
 sll $t0, $t0, 2
 la $s1, CACHE
 addu $s1, $s1, $t0
 lbu $t0, 0($s1)
 lui $t1, %hi(V_MODE)
 beq $t0, $s0, ehit
 lw $t1, %lo(V_MODE)($t1)
 jal render
 nop
 b ebuild
 nop
ehit:
 nop
 bnez $t1, ebuild
 addiu $s2, $s0, 1
 jal VSYNC
 li $a0, -1
 lui $t0, %hi(V_LAST)
 lw $t0, %lo(V_LAST)($t0)
 nop
 subu $t0, $v0, $t0
 sltiu $t0, $t0, 2
 bnez $t0, ebuild
enext:
 andi $t0, $s2, 31
 sll $t0, $t0, 2
 la $t1, CACHE
 addu $t0, $t0, $t1
 lbu $t0, 0($t0)
 lui $t2, %hi(SCRIPT)
 beq $t0, $s2, eskip
 lw $t2, %lo(SCRIPT)($t2)
 sll $t1, $s2, 2
 addu $t1, $t1, $t2
 lw $t1, 0($t1)
 li $t3, 0xff
 addu $t1, $t1, $t2
 lbu $t1, 0($t1)
 nop
 beq $t1, $t3, ebuild
 nop
 jal render
 move $a0, $s2
 b ebuild
 nop
eskip:
 addiu $s2, $s2, 1
 addiu $t0, $s0, 3
 bne $s2, $t0, enext
 nop
ebuild:
 lbu $t0, 1($s1)
 lbu $t1, 2($s1)
 lui $t2, %hi(V_BASE)
 lw $t2, %lo(V_BASE)($t2)
 lui $t3, %hi(V_CAP)
 lw $t3, %lo(V_CAP)($t3)
 la $t4, DUMMY
 sll $v1, $t1, 1
eunit:
 beqz $t1, eend
 addiu $t1, $t1, -1
 addu $t5, $t0, $t1
 slt $t6, $t5, $t3
 bnez $t6, enw
 addu $t5, $t5, $t2
 subu $t5, $t5, $t3
enw:
 jal slot
 nop
 srl $t6, $t5, 4
 ori $t6, $t6, 0x10
 andi $t5, $t5, 15
 ori $t5, $t5, 0x10
 sb $t6, 0($t4)
 sb $t5, 1($t4)
 j eunit
 addiu $t4, $t4, 2
eend:
 sb $zero, 0($t4)
 la $v0, DUMMY
 lw $ra, 0x24($sp)
 lw $s0, 0x20($sp)
 lw $s1, 0x1c($sp)
 lw $s2, 0x18($sp)
 jr $ra
 addiu $sp, $sp, 0x28
"""
SRC_C = r"""
; slot(t5) -> t5: place of a tile in VRAM.  The 640 px roll leaves the 16th column of its texture page free
; (15 tiles a row), because a tile there would need texture coordinate 256.  Uses t7, t8.
slot:
 lui $t7, %hi(V_MODE)
 lw $t7, %lo(V_MODE)($t7)
 li $t8, 137
 beqz $t7, sdone
 multu $t5, $t8
 mflo $t7
 srl $t7, $t7, 11
 addu $t5, $t5, $t7
sdone:
 jr $ra
 nop
; loader(a0 mode 0 = 320 px scenes, 1 = 640 px roll): reset the ring, pre-render the first lines
loader:
 addiu $sp, $sp, -0x28
 sw $ra, 0x20($sp)
 sw $s0, 0x1c($sp)
 lui $t0, %hi(SCRIPT)
 lw $t0, %lo(SCRIPT)($t0)
 la $t1, V_MODE
 beqz $t0, lout
 sw $a0, 0($t1)
 sw $a0, 4($t1)
 li $t2, 256
 beqz $a0, lcap
 sw $zero, 12($t1)
 li $t2, 149
lcap:
 sw $t2, 8($t1)
 la $t2, CACHE
lclear:
 sw $zero, 0($t2)
 addiu $t2, $t2, 4
 bne $t2, $t1, lclear
 nop
 bnez $a0, lhires
 li $s0, 2
lpre:
 lui $t0, %hi(SCRIPT)
 lw $t0, %lo(SCRIPT)($t0)
 sll $t1, $s0, 2
 addu $t1, $t1, $t0
 lw $t1, 0($t1)
 li $t2, 0xff
 addu $t1, $t1, $t0
 lbu $t1, 0($t1)
 lui $t3, %hi(V_RING)
 beq $t1, $t2, lsync
 lw $t3, %lo(V_RING)($t3)
 nop
 slti $t3, $t3, 160
 beqz $t3, lsync
 nop
 jal render
 move $a0, $s0
 j lpre
 addiu $s0, $s0, 1
; blank the unused 16th tile column (1 halfword x 160 lines) from the line buffer, which layout("") clears
lhires:
 jal layout
 addiu $a0, $t1, -4
 li $t0, 0x006002fc
 sw $t0, 0x10($sp)
 li $t0, 0x00a00001
 sw $t0, 0x14($sp)
 la $a1, LINE
 jal LOADIMAGE
 addiu $a0, $sp, 0x10
lsync:
 jal DRAWSYNC
 move $a0, $zero
lout:
 lw $ra, 0x20($sp)
 lw $s0, 0x1c($sp)
 jr $ra
 addiu $sp, $sp, 0x28
"""
# replacements for strlen(line) in the three cutscene drawers; the row number is on their stack.
# Each sits in the space freed by that drawer's old kanji search loop.
HOOK = """
 {get}
 addiu $sp, $sp, -0x18
 sw $ra, 0x10($sp)
 jal ensure
 {adj}
 lw $ra, 0x10($sp)
 {out}
 move $v0, $v1
 jr $ra
 addiu $sp, $sp, 0x18
"""
STUBSRC = r"""
 la $t0, PAYLOAD
 la $t1, FONTA
 la $t2, FONTA+PLEN
scopy:
 lw $t3, 0($t0)
 addiu $t0, $t0, 4
 sw $t3, 0($t1)
 addiu $t1, $t1, 4
 sltu $t3, $t1, $t2
 bnez $t3, scopy
 nop
 lui $v0, 0x801c
 j 0x800ed480
 addiu $v0, $v0, -0xf78
"""
def font_blob():
    out = bytearray()
    for c in range(0x20, 0x7F):
        adv, bits, w = font.FONT[chr(c)]
        assert w <= 8 and 1 <= adv <= 9 and bits[11] == 0, chr(c)
        out += bytes([adv]+bits[:FROWS])
    return bytes(out)
def w32(*x): return struct.pack('<%dI' % len(x), *x)
def jal(a): return 0x0C000000 | (a >> 2 & 0x3FFFFFF)
def j(a): return 0x08000000 | (a >> 2 & 0x3FFFFFF)
def patches():
    """[(address, bytes)], symbols"""
    # block layout: A = layout..glyph, B = render+ensure and C = loader+hooks go where they fit
    fb = font_blob(); assert FONTA+len(fb) <= STACK_LIMIT, hex(FONTA+len(fb))
    plen = (len(fb)+3)//4*4; assert FONTA+plen <= STACK_LIMIT
    sym = dict(SYM, PLEN=plen)
    _, la = assemble(SRC_A, BLOCK_A, dict(sym, expand=BLOCK_E, place=BLOCK_E, prep=BLOCK_E))          # blocks A and E refer to each other
    ex, le = assemble(SRC_E, BLOCK_E, dict(sym, ldone=la['ldone'], placed=la['placed'], layout=la['layout'])); sym.update(le)
    a, la = assemble(SRC_A, BLOCK_A, sym); sym.update(la)
    b, lb = assemble(SRC_B, BLOCK_B, dict(sym, slot=BLOCK_A+len(a))); sym.update(lb)
    c, lc = assemble(SRC_C, BLOCK_A+len(a), sym); sym.update(lc); assert sym['slot'] == BLOCK_A+len(a)
    print(f'code: A {len(a)}+{len(c)}/{SIZE_A}  B {len(b)}/{SIZE_B}  E {len(ex)}/{SIZE_E}  font {len(fb)}')
    assert len(a)+len(c) <= SIZE_A and len(b) <= SIZE_B and len(ex) <= SIZE_E
    st, _ = assemble(STUBSRC, STUB, sym); assert STUB+len(st) <= PAYLOAD
    p = [(BLOCK_A, a+c), (BLOCK_B, b), (BLOCK_E, ex), (STUB, st), (PAYLOAD, fb.ljust(plen, b'\0')),
         (0x800ED478, w32(j(STUB), 0)),
         (0x80122BC8, w32(j(sym['b2hook']), 0)), (0x80122F38, w32(j(sym['b3hook']), 0)),
         (0x80122250, w32(j(sym['glyph']), 0)),
         (0x800FB4C8, w32(jal(sym['loader']))), (0x800FF824, w32(jal(sym['loader']))),
         (0x801085A0, w32(jal(0x801085F0))), (0x80108BE4, w32(jal(0x80108C3C))),
         (0x80108898, w32(jal(0x80108974)))]
    asm = lambda at, s: p.append((at, assemble(s, at, sym)[0]))
    dec = " lbu $v0, 1(${p})\n lbu $v1, 0(${p})\n andi $v0, $v0, 15\n sll $v1, $v1, 4\n andi $v1, $v1, 0xf0\n j {t}\n or ${d}, $v0, $v1\n"
    asm(0x801085D4, dec.format(p='s4', t='0x80108624', d='s1'))
    asm(0x80108958, dec.format(p='s3', t='0x801089a8', d='s0'))
    asm(0x80108C20, dec.format(p='fp', t='0x80108c70', d='a0'))
    row = 'lw $a0, 0x10($sp)'
    for at, end, g, ad, o in ((0x801085F0, 0x80108624, row, 'nop', 'move $s4, $v0'), (0x80108C3C, 0x80108C70, row, 'nop', 'move $fp, $v0'),
                              (0x80108974, 0x801089A8, 'lh $a0, 4($s2)', 'addiu $a0, $a0, 2', 'nop')):
        asm(at, HOOK.format(get=g, adj=ad, out=o)); assert at+len(p[-1][1]) <= end
    asm(0x80108934, " sw $a3, 0x30($sp)\n jal ensure\n addiu $a0, $v0, 2\n lhu $s7, 0x20($sp)\n lw $a3, 0x30($sp)\n sll $t0, $s6, 4\n addu $s7, $s7, $t0\n blez $s6, 0x80108aac\n move $s3, $v0\n")
    # Tiles are drawn right to left (ensure lists them last first).  Each tile's drop shadow is painted after
    # the tile added next, so going left to right it would erase the first column of its right neighbour.
    asm(0x801088F0, " addiu $v0, $zero, 0x120\n")                                       # subtitles: block x - 16
    asm(0x80108A9C, " addiu $s7, $s7, -0x10\n")
    asm(0x801085C0, " addiu $v0, $zero, 0x120\n addu $v0, $v0, $v1\n"); asm(0x80108700, " addiu $s6, $s6, -0x10\n")     # 320 px roll
    asm(0x80108C08, " addiu $v0, $zero, 0x240\n addu $v0, $v0, $v1\n"); asm(0x80108D08, " addiu $s6, $s6, -0x20\n")     # 640 px roll
    # The roll drew texels 0-15 over 31 pixels.  The GPU steps through a texture with half a texel of rounding, so
    # that showed every column 2 pixels wide except the last (1 pixel).  16 texels over 33 pixels is exact; pixel 32
    # repeats the first column of the next tile in VRAM, which is the same line's next tile or blank.
    asm(0x80108C98, " addiu $s3, $s1, 0x10\n"); asm(0x80108CA8, " addiu $v1, $s6, 0x21\n"); asm(0x80108D04, " addiu $a2, $s6, 0x23\n")
    # menu drawers: run right to left (prep reverses the tiles, the hook moves the start to the last tile)
    asm(0x80122ED8, " addiu $s2, $s2, -0x10\n"); asm(0x8012328C, " addiu $s6, $s6, -0x1e\n")
    # double-width drawer: 15-column tiles, 30 pixels apart (it shows a 16th column only 1 pixel wide)
    asm(0x80123000, " sll $v1, $v0, 4\n"); asm(0x80123008, " subu $v0, $v1, $v0\n")
    asm(0x80123018, " sll $v1, $v0, 4\n subu $v0, $v1, $v0\n")
    # headings: style 3 (gradient + smeared bold) -> style 2 (gradient); the smear clogs proportional letters
    asm(0x80122350, " beq $v1, $v0, 0x801224d4\n")
    return p, sym
if __name__ == '__main__':
    p, s = patches()
    for a, b in p: print(hex(a), len(b))
