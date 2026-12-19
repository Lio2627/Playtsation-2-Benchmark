import ctypes as C, struct
BASE,DATA,VARS,PKT=0x100000,0x110000,0x150000,0x160000
TEX,CUBE=DATA+0x1000,0x120000
T0=10240|1<<14|6<<26|6<<30|1<<34  # 64x64 CT32 Textur
# --- Font 5x7 (Spalten) und Daten ---
G={'-':'0808080808','.':'0060600000',':':'0036360000'}
G.update(zip('0123456789','3E5149453E 00427F4000 4261514946 2141454B31 1814127F10 2745454539 3C4A494930 0171090503 3649494936 064949291E'.split()))
G.update(zip('ABCDEFGHIJKLMNOPQRSTUVWXYZ','7E1111117E 7F49494936 3E41414122 7F4141221C 7F49494941 7F09090901 3E4149497A 7F0808087F 00417F4100 2040413F01 7F08142241 7F40404040 7F020C027F 7F0408107F 3E4141413E 7F09090906 3E4151215E 7F09192946 4649494931 01017F0101 3F4040403F 1F2040201F 3F4038403F 6314081463 0708700807 6151494543'.split()))
font=b''.join(bytes.fromhex(G.get(chr(c),'00'*5)) for c in range(32,91))
# PMODE, DISPFB2, DISPLAY2 (PAL 640x512 interlaced)
d=bytearray(struct.pack('<3Q',0x66,0x1400,656|72<<12|3<<23|(2559|511<<12)<<32))
regs=[(0,1,0x4E),(0,0,0x18),(639<<16,511<<16,0x40),(0x30000,0,0x47),(1,0,0x46),(1,0,0x1A),(6,0,0),
      (0x80301808,0x3F800000,1),(0,0,5),(640*16|(512*16)<<16,0,5),
      (0,0,0x3F),(T0&0xFFFFFFFF,T0>>32,6),(0x60,0,0x14),(0,0,8),(0x116,0,0),(0x80808080,0x3F800000,1)]
REGS=DATA+len(d)
for r in regs: d+=struct.pack('<3I',*r)
FONT=DATA+len(d); d+=font; d+=bytes(-len(d)%4)
lines=[("PS2 BENCHMARK",-1,0),("FPS: ",0,0),("FRAME MS: ",4,1),("SPRITES: ",8,0),("MAX BEI 50 FPS: ",12,0),
 ("EE MHZ: ",16,1),("CPU TEST US: ",20,0),("FPU TEST US: ",24,0),("RAM RESERVIERT KB: ",28,0),
 ("VRAM BELEGT KB: ",32,0),("LAUFZEIT S: ",36,0),("TEMP: KEIN SENSOR",-1,0)]
LINES=DATA+len(d); sp=LINES+12*len(lines); blob=b''
for s,o,dec in lines:
    d+=struct.pack('<Iii',sp+len(blob),o,dec); blob+=s.encode()+b'\0'
d+=blob
# Textur-Upload-Paket
import math
def q(a,b): return struct.pack('<2Q',a,b)
tex=q(4|1<<60,14)+q(10240<<32|1<<48,0x50)+q(0,0x51)+q(64|64<<32,0x52)+q(0,0x53)+q(1024|0x8000|2<<58,0)
for y in range(64):
    for x in range(64):
        c=(255,255,255) if min(x,y)<3 or max(x,y)>60 else (240,150,20) if (x//8+y//8)&1 else (20,60+y*3,200)
        tex+=bytes(c+(128,))
# Wuerfel: 128 vorberechnete Animationsschritte zu je 56 Qwords
def rot(p,a):
    x,y,z=p; x,z=x*math.cos(a)+z*math.sin(a), z*math.cos(a)-x*math.sin(a)
    return x, y*math.cos(2*a)-z*math.sin(2*a), y*math.sin(2*a)+z*math.cos(2*a)
cube=b''
for i in range(128):
    a=i*math.tau/128; fr=q(0x13,0)
    for ax in range(3):
        for sg in (-1,1):
            def pt(u,v,w): c=[0,0,0]; c[ax]=w*sg; c[(ax+1)%3]=u; c[(ax+2)%3]=v; return rot(c,a)
            nz=pt(0,0,1)[2]
            if nz>=-0.25: continue
            sh=int(50-78*nz)
            for k in (0,1,2,1,3,2):
                u,v=k&1,k>>1; x,y,z=pt(2*u-1,2*v-1,1); w=1/(z+4)
                fr+=struct.pack('<2fQ',u*w,v*w,2)+struct.pack('<4BfQ',sh,sh,sh,128,w,1)
                fr+=struct.pack('<2HIQ',int((440+300*x*w)*16),int((330+300*y*w)*16),0,5)
    cube+=fr+q(0x13,0)*(56-len(fr)//16)
P="nop\n"*5  # R5900 Short-Loop-Bug vermeiden
asm=f"""
.text
 li $sp,0x1FFF00
 li $s7,{VARS}
 li $t0,0
clr: addu $t1,$s7,$t0
 sw $zero,0($t1)
 addiu $t0,$t0,4
 {P}
 blt $t0,64,clr
 li $t0,0x12001000
 li $t1,0x200
 sd $t1,0($t0)
 li $a0,1
 li $a1,3
 li $a2,0
 li $v1,2
 syscall
 li $t0,0x12000000
 li $t2,{DATA}
 ld $t1,0($t2)
 sd $t1,0($t0)
 ld $t1,8($t2)
 sd $t1,0x90($t0)
 ld $t1,16($t2)
 sd $t1,0xA0($t0)
 sd $zero,0xE0($t0)
 li $t0,0x1000E000
 li $t1,1
 sw $t1,0($t0)
 li $a0,0
 li $v1,0x64
 syscall
 li $t0,0x1000A000
 li $t1,{TEX}
 sw $t1,0x10($t0)
 li $t1,{len(tex)//16}
 sw $t1,0x20($t0)
 li $t1,0x101
 sw $t1,0($t0)
tw: lw $t1,0($t0)
 andi $t1,$t1,0x100
 {P}
 bnez $t1,tw
# EE-Takt: Zyklen waehrend 50 VSyncs (1 s)
 bal vsync
 mfc0 $s0,$9
 li $s1,50
mh: bal vsync
 addiu $s1,$s1,-1
 bnez $s1,mh
 mfc0 $t0,$9
 subu $t0,$t0,$s0
 li $t1,100000
 divu $zero,$t0,$t1
 mflo $t0
 sw $t0,16($s7)
# CPU-Test
 mfc0 $s0,$9
 li $t0,1000000
 li $t2,3
ct: mult $t2,$t0
 mflo $t3
 addu $t2,$t2,$t3
 xor $t2,$t2,$t0
 addiu $t0,$t0,-1
 {P}
 bnez $t0,ct
 mfc0 $t1,$9
 subu $t1,$t1,$s0
 li $t2,295
 divu $zero,$t1,$t2
 mflo $t1
 sw $t1,20($s7)
# FPU-Test
 li $t0,0x3F800001
 mtc1 $t0,$f0
 mtc1 $t0,$f1
 mtc1 $zero,$f2
 mfc0 $s0,$9
 li $t0,1000000
ft: mul.s $f0,$f0,$f1
 add.s $f2,$f2,$f0
 addiu $t0,$t0,-1
 {P}
 bnez $t0,ft
 mfc0 $t1,$9
 subu $t1,$t1,$s0
 li $t2,295
 divu $zero,$t1,$t2
 mflo $t1
 sw $t1,24($s7)
 li $t0,100
 sw $t0,8($s7)
 li $t0,1024
 sw $t0,28($s7)
 li $t0,2576
 sw $t0,32($s7)
 li $t0,1
 sw $t0,40($s7)
 mfc0 $t0,$9
 sw $t0,48($s7)

frame:
 mfc0 $s6,$9
 li $s0,{PKT+16}
 lw $t0,40($s7)
 li $t1,160
 mul $a0,$t0,$t1
 li $t1,0xA0000
 or $a0,$a0,$t1
 li $a1,0
 li $a2,0x4C
 bal put
 li $s1,{REGS}
 li $s2,{len(regs)}
st: lw $a0,0($s1)
 lw $a1,4($s1)
 lw $a2,8($s1)
 bal put
 addiu $s1,$s1,12
 addiu $s2,$s2,-1
 bnez $s2,st
 li $s1,0
sl: li $a0,0
 li $a1,0
 li $a2,3
 bal put
 srl $t3,$s6,22
 li $t0,37
 mul $t1,$s1,$t0
 addu $t1,$t1,$t3
 andi $t1,$t1,511
 li $t0,53
 mul $t2,$s1,$t0
 addu $t2,$t2,$t3
 andi $t2,$t2,415
 sll $t4,$t1,4
 sll $t2,$t2,20
 or $t4,$t4,$t2
 move $a0,$t4
 li $a2,5
 bal put
 li $a0,0x04000400
 li $a2,3
 bal put
 li $t0,0x06000600
 addu $a0,$t4,$t0
 li $a2,5
 bal put
 addiu $s1,$s1,1
 lw $t0,8($s7)
 blt $s1,$t0,sl
# Wuerfel kopieren
 lw $t0,60($s7)
 addiu $t1,$t0,1
 sw $t1,60($s7)
 andi $t0,$t0,127
 li $t1,896
 mul $t0,$t0,$t1
 li $t1,{CUBE}
 addu $t0,$t0,$t1
 li $t2,56
cp: lw $a0,0($t0)
 lw $a1,4($t0)
 lw $a2,8($t0)
 bal put
 addiu $t0,$t0,16
 addiu $t2,$t2,-1
 bnez $t2,cp
 bal send

 li $s0,{PKT+16}
 li $a0,6
 li $a1,0
 li $a2,0
 bal put
 li $a0,0x80000000
 lui $a1,0x3F80
 li $a2,1
 bal put
 li $a0,0x00100010
 li $a1,0
 li $a2,5
 bal put
 li $a0,{310*16|(270*16)<<16}
 bal put
 li $a0,0x80FFFFFF
 lui $a1,0x3F80
 li $a2,1
 bal put
 li $s1,0
ln: li $t0,12
 mul $t0,$s1,$t0
 li $t1,{LINES}
 addu $t0,$t0,$t1
 sw $t0,52($s7)
 lw $s3,0($t0)
 li $t0,{20*16}
 mul $s2,$s1,$t0
 addiu $s2,$s2,{20*16}
 li $s4,{32*16}
 sw $s4,56($s7)
 bal text
 lw $t0,52($s7)
 lw $t1,4($t0)
 bltz $t1,nx
 lw $a3,8($t0)
 addu $t1,$t1,$s7
 lw $a0,0($t1)
 li $t0,{VARS+220}
 sb $zero,0($t0)
 li $t1,10
 li $t2,0
nm: divu $zero,$a0,$t1
 mfhi $t3
 mflo $a0
 addiu $t3,$t3,48
 addiu $t0,$t0,-1
 sb $t3,0($t0)
 addiu $t2,$t2,1
 bne $t2,$a3,nk
 addiu $t0,$t0,-1
 li $t3,46
 sb $t3,0($t0)
nk: {P}
 bnez $a0,nm
 ble $t2,$a3,nm
 move $s3,$t0
 bal text
nx: addiu $s1,$s1,1
 blt $s1,{len(lines)},ln
 bal send
 mfc0 $t0,$9
 subu $t0,$t0,$s6
 li $t1,29491
 divu $zero,$t0,$t1
 mflo $t0
 sw $t0,4($s7)
 bal vsync
 lw $t0,40($s7)
 li $t1,160
 mul $t2,$t0,$t1
 ori $t2,$t2,0x1400
 li $t1,0x12000090
 sd $t2,0($t1)
 xori $t0,$t0,1
 sw $t0,40($s7)
# 1x pro Sekunde: FPS und Last anpassen
 lw $t0,44($s7)
 addiu $t0,$t0,1
 sw $t0,44($s7)
 mfc0 $t4,$9
 lw $t2,48($s7)
 subu $t1,$t4,$t2
 li $t3,294912000
 bltu $t1,$t3,frame
 sw $t4,48($s7)
 sw $zero,44($s7)
 li $t3,294912
 divu $zero,$t1,$t3
 mflo $t1
 li $t3,1000
 mul $t0,$t0,$t3
 srl $t3,$t1,1
 addu $t0,$t0,$t3
 divu $zero,$t0,$t1
 mflo $t0
 sw $t0,0($s7)
 lw $t1,36($s7)
 addiu $t1,$t1,1
 sw $t1,36($s7)
 lw $t1,8($s7)
 blt $t0,50,down
 lw $t2,12($s7)
 ble $t1,$t2,up
 sw $t1,12($s7)
up: bge $t1,5000,frame
 addiu $t1,$t1,100
 sw $t1,8($s7)
 b frame
down: ble $t1,100,frame
 addiu $t1,$t1,-100
 sw $t1,8($s7)
 b frame

# Text: s3=String, s2=y, Start-x in 56(s7)
text: move $s5,$ra
 lw $s4,56($s7)
tc: lbu $t0,0($s3)
 beqz $t0,td
 addiu $s3,$s3,1
 addiu $t0,$t0,-32
 li $t1,5
 mul $t0,$t0,$t1
 li $t1,{FONT}
 addu $t6,$t0,$t1
 li $t7,0
co: addu $t1,$t6,$t7
 lbu $t8,0($t1)
 li $t9,0
ro: srlv $t1,$t8,$t9
 andi $t1,$t1,1
 beqz $t1,sk
 li $t1,32
 mul $a0,$t7,$t1
 addu $a0,$a0,$s4
 mul $t2,$t9,$t1
 addu $t2,$t2,$s2
 sll $t2,$t2,16
 or $a0,$a0,$t2
 li $a1,0
 li $a2,5
 bal put
 li $t2,0x00200020
 addu $a0,$a0,$t2
 bal put
sk: addiu $t9,$t9,1
 {P}
 blt $t9,7,ro
 addiu $t7,$t7,1
 blt $t7,5,co
 addiu $s4,$s4,{12*16}
 b tc
td: sw $s4,56($s7)
 jr $s5

put: sw $a0,0($s0)
 sw $a1,4($s0)
 sw $a2,8($s0)
 sw $zero,12($s0)
 addiu $s0,$s0,16
 jr $ra

send: move $s5,$ra
 li $a0,0
 li $a1,0
 li $a2,0x61
 bal put
 li $t0,{PKT}
 subu $s3,$s0,$t0
 srl $s3,$s3,4
 addiu $t2,$s3,-1
 ori $t2,$t2,0x8000
 sw $t2,0($t0)
 lui $t2,0x1000
 sw $t2,4($t0)
 li $t2,14
 sw $t2,8($t0)
 sw $zero,12($t0)
 li $a0,0
 li $v1,0x64
 syscall
 li $t0,0x12001000
 li $t1,2
 sd $t1,0($t0)
 li $t0,0x1000A000
 li $t1,{PKT}
 sw $t1,0x10($t0)
 sw $s3,0x20($t0)
 sync
 li $t1,0x101
 sw $t1,0($t0)
dw: lw $t1,0($t0)
 andi $t1,$t1,0x100
 {P}
 bnez $t1,dw
 li $t0,0x12001000
fw: lw $t1,0($t0)
 andi $t1,$t1,2
 {P}
 beqz $t1,fw
 jr $s5

vsync: li $t0,0x12001000
 li $t1,8
 sd $t1,0($t0)
vw: lw $t1,0($t0)
 andi $t1,$t1,8
 {P}
 beqz $t1,vw
 jr $ra
"""
import re
# LLVM fuegt bei Makro-Branches (blt/ble/bge/bltu...) keinen Delay-Slot-NOP ein -> selbst ergaenzen
asm=re.sub(r"(?m)^((?:\w+:)? *(?:blt|ble|bge|bgt|bltu|bleu|bgeu|bgtu) .*)$",r"\1\n nop",asm)
asm=re.sub(r"(?m)^ mul (\$\w+),(\$\w+),(\$\w+)$",r" multu \2,\3\n mflo \1",asm).encode()
# --- Assemblieren mit libLLVM ---
L=C.CDLL('libLLVM.so.20.1'); V=C.c_void_p
def f(n,res,*a):
    x=getattr(L,n); x.restype=res; x.argtypes=list(a); return x
for n in ('TargetInfo','Target','TargetMC','AsmParser','AsmPrinter'): f('LLVMInitializeMips'+n,None)()
tr=b'mipsel-unknown-elf'; t=V(); err=C.c_char_p()
assert not f('LLVMGetTargetFromTriple',C.c_int,C.c_char_p,V,V)(tr,C.byref(t),C.byref(err))
tm=f('LLVMCreateTargetMachine',V,V,C.c_char_p,C.c_char_p,C.c_char_p,C.c_int,C.c_int,C.c_int)(t,tr,b'mips3',b'',0,1,0)
m=f('LLVMModuleCreateWithName',V,C.c_char_p)(b'm')
f('LLVMSetTarget',None,V,C.c_char_p)(m,tr)
f('LLVMSetModuleInlineAsm2',None,V,C.c_char_p,C.c_size_t)(m,asm,len(asm))
buf=V()
assert not f('LLVMTargetMachineEmitToMemoryBuffer',C.c_int,V,V,C.c_int,V,V)(tm,m,1,C.byref(err),C.byref(buf))
obj=C.string_at(f('LLVMGetBufferStart',V,V)(buf),f('LLVMGetBufferSize',C.c_size_t,V)(buf))
shoff=struct.unpack_from('<I',obj,32)[0]; esz,num,si=struct.unpack_from('<3H',obj,46)
sh=[struct.unpack_from('<10I',obj,shoff+i*esz) for i in range(num)]
name=lambda s: obj[sh[si][4]+s[0]:].split(b'\0')[0]
sec={name(s):obj[s[4]:s[4]+s[5]] for s in sh}
assert not sec.get(b'.rel.text'), 'Relocations uebrig'
code=sec[b'.text']
ops=[w[0]>>26 for w in struct.iter_unpack('<I',code)]
assert 0x3F in ops and 0x37 in ops and len(code)<DATA-BASE
img=code+bytes(DATA-BASE-len(code))+bytes(d)
img+=bytes(TEX-BASE-len(img))+tex
img+=bytes(CUBE-BASE-len(img))+cube
hdr=struct.pack('<4s5B7x2H5I6H',b'\x7fELF',1,1,1,0,0,2,8,1,BASE,52,0,0x20924001,52,32,1,40,0,0)
ph=struct.pack('<8I',1,0x1000,BASE,BASE,len(img),0x100000,7,0x1000)
open('/mnt/user-data/outputs/PS2BENCH.ELF','wb').write(hdr+ph+bytes(0x1000-84)+img)
print('ok, code',len(code),'bytes')
