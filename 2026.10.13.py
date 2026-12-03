import math
from itertools import product
from Crypto.Util.number import long_to_bytes
from sympy.ntheory.residue_ntheory import nthroot_mod

n = 8250871280281573979365095715711359115372504458973444367083195431861307534563246537364248104106494598081988216584432003199198805753721448450911308558041115465900179230798939615583517756265557814710419157462721793864532239042758808298575522666358352726060578194045804198551989679722201244547561044646931280001
e = 3
c = 945272793717722090962030960824180726576357481511799904903841312265308706852971155205003971821843069272938250385935597609059700446530436381124650731751982419593070224310399320617914955227288662661442416421725698368791013785074809691867988444306279231013360024747585261790352627234450209996422862329513284149

# 第一步：n = (p1 p2 p3 p4)^2 是完全平方
A = math.isqrt(n)
assert A * A == n

# 第二步：A 的分解（4 个 128 位素数，来自 factordb）
ps = [
    218566259296037866647273372633238739089,
    223213222467584072959434495118689164399,
    225933944608558304529179430753170813347,
    260594583349478633632570848336184053653,
]
assert math.prod(ps) == A

mods = [p * p for p in ps]


def roots_mod_p2(c, p):
    """解 x^3 = c (mod p^2)：mod p 求根 + Hensel 提升。"""
    p2 = p * p
    out = []
    for x in nthroot_mod(c % p, 3, p, all_roots=True) or []:
        s = ((pow(x, 3, p2) - c) % p2) // p       # x^3 - c = p*s (mod p^2)
        t = (-s * pow(3 * x * x % p, -1, p)) % p  # (x + t*p)^3 = c (mod p^2)
        out.append((x + t * p) % p2)
    return out


def crt(residues, moduli):
    M = math.prod(moduli)
    x = 0
    for r, m in zip(residues, moduli):
        Mi = M // m
        x = (x + r * Mi * pow(Mi, -1, m)) % M
    return x


sets = [roots_mod_p2(c, p) for p in ps]
print("roots per p^2:", [len(s) for s in sets])

for combo in product(*sets):
    m = crt(list(combo), mods)
    b = long_to_bytes(m)
    if b"{" in b and b"}" in b:
        print("flag:", b)
