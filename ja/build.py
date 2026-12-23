#!/usr/bin/env python3
# Essay Icey 非公式 日本語版の 組み立て。元の ROM (../essay_icey.nes) の 文を 入れかえ、かなを 背景の 空きタイルに 置く。
# usage: python3 build.py <出力.nes>
# しくみ: 会話は 128 バイト ($64 + 30 字 + $65 …) を そのまま VRAM に 書くので、字の 番号 = タイルの 番号。
#  英字・数字・記号は 元の まま。かなは 背景の 表 0 の 空きタイル ($A0-$FF, $68-$6F, $5B-$5F, $19-$1F, $22-$2B) に 置く
import sys, os, json
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); from text import T, END
FONT = json.load(open(H + '/kana8.json', encoding='utf-8'))
rom = bytearray(open(H + '/../essay_icey.nes', 'rb').read()); CHR = 16 + 0x8000
PUN = {}  # 。、 は 下の 空きタイルに 本物の 形で 置く (2026-12-16。前は . , で 代用)
allc = set(c for v in T.values() for s in v for c in s) | set(c for _, j in END for c in j)
kana = sorted(c for c in allc if ord(c) > 127 and c not in '。、')
SLOTS = list(range(0xa0, 0x100)) + list(range(0x68, 0x70)) + list(range(0x5b, 0x60)) + list(range(0x19, 0x20)) + list(range(0x22, 0x2c))
assert len(kana) <= len(SLOTS), (len(kana), len(SLOTS))
for t in SLOTS: assert not any(rom[CHR + t * 16:CHR + t * 16 + 16]), hex(t)
M = dict(zip(kana, SLOTS))
# かなの 置き場は 満員なので、。と 、 は 空いて いて 文に 出ない「/」「-」の タイルに 置く
assert not any(rom[CHR + 0x2f * 16:CHR + 0x30 * 16]) and not any(rom[CHR + 0x2d * 16:CHR + 0x2e * 16])
M['。'] = 0x2f; M['、'] = 0x2d
for c, t in M.items():
    g = bytes(FONT[c]); rom[CHR + t * 16:CHR + t * 16 + 16] = g + g
def enc(s, w):
    s = ''.join(PUN.get(c, c) for c in s); assert len(s) <= w, (s, len(s))
    return bytes(M[c] if c in M else ord(c) for c in s.ljust(w))
# 元の 文
src = open(H + '/../chucks_prg.p65').read().split('\n'); import re
blocks = {}; cur = None
for l in src:
    m = re.match(r'^(\w+):', l)
    if m: cur = m.group(1)
    m = re.match(r'^\.byte "(.*)"', l)
    if m and cur in T: blocks.setdefault(cur, []).append(m.group(1))
def box(lines): return b'\x64' + b'\x65\x64'.join(l for l in lines) + b'\x65'
assert set(blocks) == set(T), set(blocks) ^ set(T)
ADDR = {}   # 会話の 名前 → CPU の 番地 (声を 変える 表に 使う)
for k, ja in T.items():
    o = box([s.encode() for s in blocks[k]]); assert rom.count(o) == 1, (k, rom.count(o))
    n = box([enc(s, 30) for s in (ja + [''] * 4)[:4]]); assert len(n) == 128
    i = rom.find(o); rom[i:i + 128] = n; ADDR[k] = 0x8000 + i - 16
for en, ja in END:
    o = en.encode(); assert rom.count(o) == 1, en
    s = ''.join(PUN.get(c, c) for c in ja); p = (32 - len(s)) // 2
    rom[rom.find(o):rom.find(o) + 32] = enc(' ' * p + s, 32)
# 題の 画面の「CHUCKS CHALLENGE」(= チャックの 挑戦) を かなに (2026-12-16、持ち主の 指示)。字の 番号 = タイルの 番号
o = bytes(8) + b'CHUCKS\x00CHALLENGE' + bytes(8); assert rom.count(o) == 1
s = 'チャックの ちょうせん'; p = (32 - len(s)) // 2
rom[rom.find(o):rom.find(o) + 32] = bytes(M[c] if c in M else 0 for c in ' ' * p + s + ' ' * (32 - p - len(s)))
# 会話を 1 行 おきに、1 字ずつ「ピッ」と 鳴らして 出す (2026-12-16、持ち主の 指示)。窓は 7 行 あるので 0・2・4・6 行目に 書く。
# write_text ($8959) を あき場所の 新しい 手順へ とばす。vblank ごとに「空白・線を まとめて + 字 1 つ」を 書き、字なら 音を 出す。
# 音は 使われて いない DMC (サンプル) の 音で 鳴らす (曲の 4 つの 音を じゃま しない)。番地 $07F0 は 空いて いる RAM
P = 16
def asm(org, items):   # 小さな アセンブラ: bytes / ('L', 名前) で 場所 / ('B', 命令, 名前) で 分岐 / ('A', 命令, 名前) で 絶対番地
    lab, out, fix = {}, bytearray(), []
    for it in items:
        if isinstance(it, bytes): out += it
        elif it[0] == 'L': lab[it[1]] = org + len(out)
        elif it[0] == 'B': out += bytes([it[1], 0]); fix.append(('B', len(out) - 1, it[2]))
        elif it[0] == 'A': out += bytes([it[1], 0, 0]); fix.append(('A', len(out) - 2, it[2]))
    for k, at, nm in fix:
        if k == 'B': d = lab[nm] - (org + at + 1); assert -128 <= d < 128; out[at] = d & 0xFF
        else: a = lab[nm.split('+')[0]] + int(nm.split('+')[1] if '+' in nm else 0); out[at:at + 2] = bytes([a & 0xFF, a >> 8])
    return bytes(out)
W = bytes([0xA0, 0x00, 0xA2, 0x80, 0x20, 0x9E, 0x81, 0xA9, 0x26, 0x8D, 0x06, 0x20, 0xA9, 0xA0, 0x8D, 0x06, 0x20, 0xB1, 0x09])
assert rom[P + 0x0959:P + 0x0959 + len(W)] == W
NEW = 0xF100; SMP = 0xF300; assert not any(rom[P + NEW - 0x8000 - 16:P + SMP - 0x8000 + 0xC0])
# 声: キャラごとに DMC の 速さ (高さ) と サンプル (音色) を かえる。会話の 番地で 表を ひく
SA, SB, SC = SMP, SMP + 0x40, SMP + 0x80     # A: 三角波 / B: 高い 三角波 / C: ざらざら (ジャックの なぞの ことば)
VOICE = [  # (速さ, サンプル)  およその 高さ
  (14, SA),   # 0 チャック: 1040 Hz
  (11, SA),   # 1 ジョン (上司): 580 Hz、低く えらそう
  (15, SA),   # 2 ジェリー: 1380 Hz、気弱
  (13, SB),   # 3 ケン: 1780 Hz、さわがしい
  (13, SA),   # 4 アレックス: 890 Hz
  (14, SA),   # 5 ジャック: 字ごとに 高く 低く とんちんかん (JR の 表)
  (12, SA),   # 6 スコット: 700 Hz
  (9, SA),    # 7 よっぱらいの スコット: 470 Hz
  (15, SB)]   # 8 コンピューター: 2760 Hz、電子音
WHO = {'john': 1, 'jerry': 2, 'ken': 3, 'alex': 4, 'jack': 5, 'scott': 6, 'comp': 8}
def who(k): return 7 if k == 'scott_text_12' else WHO.get(k.split('_')[0], 0)
TAB = b''.join(bytes([ADDR[k] & 0xFF, ADDR[k] >> 8, who(k)]) for k in T); assert len(TAB) < 256
code = asm(NEW, [b'\xA2\x00',                # ldx #0
  ('L', 'T'), ('A', 0xBD, 'TAB'), b'\xC5\x09', ('B', 0xD0, 'X'),   # 表の 番地と arg1・arg2 を くらべる
  ('A', 0xBD, 'TAB+1'), b'\xC5\x0A', ('B', 0xD0, 'X'),
  ('A', 0xBD, 'TAB+2'), ('A', 0x4C, 'V'),
  ('L', 'X'), b'\xE8\xE8\xE8', bytes([0xE0, len(TAB)]), ('B', 0xD0, 'T'),
  b'\xA9\x00',                               # 表に なければ チャックの 声
  ('L', 'V'), b'\x8D\xF1\x07',
  b'\xA0\x00',                               # ldy #0
  ('L', 'L'), b'\x20\x9E\x81',              # L: jsr wait_vblank
  b'\x98\x29\xE0\x8D\xF0\x07',           # tya / and #$e0 / sta $07f0     (行 × 32)
  b'\x98\x18\x6D\xF0\x07',                # tya / clc / adc $07f0          (y + 行 × 32 = 1 行 おき)
  b'\x18\x69\xA0\x48',                     # clc / adc #$a0 / pha
  b'\xA9\x26\x69\x00\x8D\x06\x20',      # lda #$26 / adc #0 / sta $2006
  b'\x68\x8D\x06\x20',                     # pla / sta $2006
  ('L', 'I'), b'\xB1\x09\x8D\x07\x20\xC8',  # I: lda (arg1),y / sta $2007 / iny
  b'\xC9\x20', ('B', 0xF0, 'S'),             # 空白なら 音なし
  b'\xC9\x64', ('B', 0xF0, 'S'),             # 左の 線
  b'\xC9\x65', ('B', 0xF0, 'S'),             # 右の 線
  b'\xAE\xF1\x07',                         # ldx $07f1  (この 会話の 声)
  b'\xE0\x05', ('B', 0xD0, 'R'),             # ジャック (5) だけ 字ごとに 高さを とびとびに
  b'\x98\x29\x07\xAA', ('A', 0xBD, 'JR'), ('A', 0x4C, 'R2'),   # tya / and #7 / tax / lda JR,x
  ('L', 'R'), ('A', 0xBD, 'VR'),               # lda VR,x  (速さ = 高さ)
  ('L', 'R2'), b'\x8D\x10\x40\xAE\xF1\x07',   # sta $4010 / ldx $07f1
  b'\xA9\x40\x8D\x11\x40',                # 音の 起点
  ('A', 0xBD, 'VS'), b'\x8D\x12\x40',       # lda VS,x / sta $4012  (サンプル = 音色)
  b'\xA9\x02\x8D\x13\x40',                # 長さ 33 バイト (約 8 ミリ秒)
  b'\xA9\x0F\x8D\x15\x40\xA9\x1F\x8D\x15\x40',   # DMC を 止めて から 鳴らす (ほかの 4 つは 鳴らした まま)
  ('A', 0x4C, 'N'),                            # jmp N  (字 1 つで この vblank は おわり)
  ('L', 'S'), b'\x98\x29\x1F', ('B', 0xD0, 'I'),   # S: 同じ 行の あいだは 続けて 書く
  ('L', 'N'), b'\xA9\x00\x8D\x05\x20\x8D\x05\x20',   # N: スクロールを 0 に
  b'\xC0\x80', ('B', 0xD0, 'L'),             # cpy #$80 / bne L
  b'\x60',
  ('L', 'TAB'), TAB, ('L', 'VR'), bytes(r for r, _ in VOICE), ('L', 'VS'), bytes((a - 0xC000) // 64 for _, a in VOICE),
  ('L', 'JR'), bytes([15, 10, 13, 8, 14, 11, 15, 9])])   # ジャックの 高さの 順 (1380〜470 Hz を 行き来)
assert NEW + len(code) <= SMP
rom[P + NEW - 0x8000:P + NEW - 0x8000 + len(code)] = code
# 音の サンプル: 1 が 12 回・0 が 12 回 (約 1380 Hz の 三角波) を 33 バイト ぶん。ビットは 下の 位から
def put(at, bits): rom[P + at - 0x8000:P + at - 0x8000 + 33] = bytes(sum(bits[k * 8 + b] << b for b in range(8)) for k in range(33))
put(SA, ([1] * 12 + [0] * 12) * 11)
put(SB, ([1] * 6 + [0] * 6) * 22)
import random; rnd = random.Random(8); put(SC, [rnd.randint(0, 1) for _ in range(264)])
rom[P + 0x0959:P + 0x095C] = bytes([0x4C, NEW & 0xFF, NEW >> 8])
# ふだんの 歩きを 元の 2 倍、B を 押して いる 間は 4 倍の 速さに (2026-12-16、持ち主の 指示)。
# main の「jsr update_position」($805A) を 下の 手順に かえ、update_position を 2 回 (B なら 4 回) よぶ
# (毎回 消える player_moving を もどして)。元の con1 は ときどき 乱れるので、B は ここで コントローラーを 読みなおす
UP = bytes([0x20, 0x67, 0x8A]); assert rom[P + 0x005A:P + 0x005D] == UP and rom[P + 0x0A67:P + 0x0A6B] == bytes([0xA5, 0x03, 0xF0, 0x78])
DASH = 0xF080; assert not any(rom[P + DASH - 0x8000 - 8:P + DASH - 0x8000 + 64])
code = bytes([0xA5, 0x03, 0x48,            # lda player_moving / pha
  0x20, 0x67, 0x8A,                        # jsr update_position   (1 回目)
  0x68, 0x48, 0x85, 0x03,                  # pla / pha / sta player_moving
  0x20, 0x67, 0x8A,                        # jsr update_position   (2 回目)
  0xA9, 0x01, 0x8D, 0x16, 0x40,            # lda #1 / sta $4016   (読みなおし)
  0x4A, 0x8D, 0x16, 0x40,                  # lsr / sta $4016
  0xAD, 0x16, 0x40,                        # lda $4016  (A ボタン、すてる)
  0xAD, 0x16, 0x40, 0x29, 0x01,            # lda $4016 / and #1  (B ボタン)
  0xF0, 0x0D,                              # beq おわり
  0x68, 0x48, 0x85, 0x03, 0x20, 0x67, 0x8A,# pla / pha / sta / jsr  (3 回目)
  0x68, 0x85, 0x03, 0x4C, 0x67, 0x8A,      # pla / sta / jmp update_position  (4 回目)
  0x68, 0x60])                             # おわり: pla / rts
assert code[30] == 0xF0 and 32 + code[31] == len(code) - 2   # 分岐の 行き先
rom[P + DASH - 0x8000:P + DASH - 0x8000 + len(code)] = code
rom[P + 0x005A:P + 0x005D] = bytes([0x20, DASH & 0xFF, DASH >> 8])
# 元からの バグ直し: clear_text ($892A) は 7 行 (224 バイト) を 1 回の vblank で 書くので 時間が 足りず、
# 描いて いる 最中に はみ出して 窓の 線が こわれる。1 行ずつ vblank を 待って 消す 手順に かえる
CL = bytes([0x20, 0x9E, 0x81, 0xA9, 0x26, 0x8D, 0x06, 0x20, 0xA9, 0xA0, 0x8D, 0x06, 0x20, 0xA0, 0x07])
assert rom[P + 0x092A:P + 0x092A + len(CL)] == CL
CLR = 0xF0C0
code = bytes([0xA0, 0x00,                  # ldy #0
  0x20, 0x9E, 0x81,                        # L: jsr wait_vblank
  0x98, 0x0A, 0x0A, 0x0A, 0x0A, 0x0A,      # tya / asl ×5  (行 × 32)
  0x18, 0x69, 0xA0, 0x48,                  # clc / adc #$a0 / pha
  0xA9, 0x26, 0x69, 0x00, 0x8D, 0x06, 0x20,# lda #$26 / adc #0 / sta $2006
  0x68, 0x8D, 0x06, 0x20,                  # pla / sta $2006
  0xA9, 0x64, 0x8D, 0x07, 0x20,            # 左の 線
  0xA9, 0x20, 0xA2, 0x1E,                  # lda #' ' / ldx #30
  0x8D, 0x07, 0x20, 0xCA, 0xD0, 0xFA,      # I: sta $2007 / dex / bne I
  0xA9, 0x65, 0x8D, 0x07, 0x20,            # 右の 線
  0xA9, 0x00, 0x8D, 0x05, 0x20, 0x8D, 0x05, 0x20,  # スクロールを 0 に
  0xC8, 0xC0, 0x07, 0xD0, 0xC7,            # iny / cpy #7 / bne L
  0x60])
assert code[39] == 0xD0 and 41 + code[40] - 256 == 35 and code[-3] == 0xD0 and len(code) - 1 + code[-2] - 256 == 2
rom[P + CLR - 0x8000:P + CLR - 0x8000 + len(code)] = code
rom[P + 0x092A:P + 0x092D] = bytes([0x4C, CLR & 0xFF, CLR >> 8])
open(sys.argv[1], 'wb').write(rom)
print('kana %d / %d tiles' % (len(kana), len(SLOTS)))
