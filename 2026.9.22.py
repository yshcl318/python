#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
混合加密图像密码系统
====================
非对称外壳：cryptography 库 RSA-OAEP，用接收方公钥封装随机种子
对称内核：位级 Arnold 置换 + 链式模加扩散，多轮交替（R=3）
传输封装：容器头部存 种子密文 + 公开参数 + MAC，尾部存密图
分析输出：NPCR / UACI / 相关性 / 信息熵 / 密钥敏感性 / 直方图对比

依赖：numpy, Pillow, matplotlib, cryptography
用法：修改main()中的图片路径就可以正常编译
"""

import os, sys, math, time, secrets, struct, hmac, hashlib
import numpy as np
from PIL import Image
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei']
plt.rcParams['axes.unicode_minus'] = False
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives import hashes, serialization

MAGIC    = b'ICRY'
VERSION  = 1
HASH     = hashlib.sha256
HLEN     = 32          # SHA-256 输出长度
SEED_LEN = 32          # 随机种子 256 bit

# ============================================================
# 一、公钥封装（cryptography RSA-OAEP）+ 矩阵模逆工具
# ============================================================

def _egcd(a, b):
    if b == 0:
        return a, 1, 0
    g, x, y = _egcd(b, a % b)
    return g, y, x - (a // b) * y


def modinv(x, m):
    g, inv, _ = _egcd(x % m, m)
    if g != 1:
        raise ValueError('模逆不存在')
    return inv % m


def _oaep():
    return padding.OAEP(mgf=padding.MGF1(algorithm=hashes.SHA256()),
                        algorithm=hashes.SHA256(), label=None)


def load_or_create_keys(path, bits=2048):
    """加载或生成 PEM 私钥（首次自动生成并落盘）"""
    if os.path.exists(path):
        with open(path, 'rb') as f:
            priv = serialization.load_pem_private_key(f.read(), password=None)
    else:
        priv = rsa.generate_private_key(public_exponent=65537, key_size=bits)
        pem = priv.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        )
        with open(path, 'wb') as f:
            f.write(pem)
    return priv


def rsa_encrypt(pub, msg):
    """用接收方公钥加密（pub = 公钥对象）"""
    return pub.encrypt(msg, _oaep())


def rsa_decrypt(priv, ct):
    """用接收方私钥解密（priv = 私钥对象）"""
    return priv.decrypt(ct, _oaep())


# ============================================================
# 二、KDF：把一个种子展开成多个独立子密钥（域分离）
# ============================================================

def kdf(seed, label, length):
    out = bytearray()
    c = 0
    while len(out) < length:
        out += hmac.new(seed, label.encode() + c.to_bytes(4, 'big'), HASH).digest()
        c += 1
    return bytes(out[:length])


# ============================================================
# 三、参数化 Arnold 矩阵（密钥控制，保证双射）
# ============================================================

def derive_matrix(seed, tag, N):
    """从种子派生有效 Arnold 矩阵 (a,b,c,d,e,f)，det 与 N 互素且非退化"""
    ctr = 0
    while True:
        raw = kdf(seed, f"matrix|{tag}|{ctr}", 24)
        a = int.from_bytes(raw[0:4], 'big') % N
        b = int.from_bytes(raw[4:8], 'big') % N
        c = int.from_bytes(raw[8:12], 'big') % N
        d = int.from_bytes(raw[12:16], 'big') % N
        e = int.from_bytes(raw[16:20], 'big') % N
        f = int.from_bytes(raw[20:24], 'big') % N
        if math.gcd((a * d - b * c) % N, N) != 1:      # 双射条件
            ctr += 1; continue
        if (a, b, c, d) == (1 % N, 0, 0, 1 % N):        # 恒等（白加密）
            ctr += 1; continue
        a2 = (a * a + b * c) % N; b2 = (a * b + b * d) % N
        c2 = (c * a + d * c) % N; d2 = (c * b + d * d) % N
        if (a2, b2, c2, d2) == (1 % N, 0, 0, 1 % N):    # 二阶退化
            ctr += 1; continue
        return a, b, c, d, e, f


def invert_matrix(a, b, c, d, e, f, N):
    """返回仿射映射 p' = A p + t 的逆映射参数"""
    di = modinv((a * d - b * c) % N, N)
    ai = (d * di) % N;  bi = (-b * di) % N
    ci = (-c * di) % N; dii = (a * di) % N
    ei = (-(ai * e + bi * f)) % N
    fi = (-(ci * e + dii * f)) % N
    return ai, bi, ci, dii, ei, fi


def affine_permute(plane, a, b, c, d, e, f, N):
    """对单个 N×N 平面做仿射 Arnold 置换：out[x',y'] = in[x,y]"""
    idx = np.arange(N)
    X, Y = np.meshgrid(idx, idx, indexing='ij')
    Xp = (a * X + b * Y + e) % N
    Yp = (c * X + d * Y + f) % N
    out = np.empty_like(plane)
    out[Xp, Yp] = plane[X, Y]
    return out


# ============================================================
# 四、链式模加扩散（跨位置反馈，保证雪崩）
# ============================================================

def chain_encrypt(x, k, iv):
    """c[j] = (x[j] + k[j] + c[j-1]) mod 256，用累加和向量化"""
    s = np.cumsum(x.astype(np.int64) + k.astype(np.int64))
    return ((iv + s) % 256).astype(np.uint8)


def chain_decrypt(c, k, iv):
    """x[j] = (c[j] - k[j] - c[j-1]) mod 256"""
    c64 = c.astype(np.int64)
    prev = np.empty_like(c64)
    prev[0] = iv
    prev[1:] = c64[:-1]
    return ((c64 - k.astype(np.int64) - prev) % 256).astype(np.uint8)


# ============================================================
# 五、位级 Arnold：按位平面做置换（改变像素数值 → 直方图）
# ============================================================

def bytes_to_planes(buf, N, C):
    arr = buf.reshape(N, N, C)
    bits = np.unpackbits(arr, axis=2)                 # (N,N,8C)
    return np.moveaxis(bits, 2, 0).astype(np.uint8)   # (8C,N,N)


def planes_to_bytes(planes, N, C):
    bits = np.moveaxis(planes, 0, 2)                  # (N,N,8C)
    arr = np.packbits(bits, axis=2)                   # (N,N,C)
    return arr.reshape(-1)


# ============================================================
# 六、加解密内核：位级 Arnold 与链式扩散多轮交替
# ============================================================

def cipher_core(buf, N, C, seed, R):
    P = 8 * C
    for rnd in range(1, R + 1):
        planes = bytes_to_planes(buf, N, C)
        for p in range(P):
            m = derive_matrix(seed, f"r{rnd}p{p}", N)
            planes[p] = affine_permute(planes[p], *m, N)
        buf = planes_to_bytes(planes, N, C)
        k = np.frombuffer(kdf(seed, f"stream|{rnd}", buf.size), np.uint8)
        iv = kdf(seed, f"iv|{rnd}", 1)[0]
        buf = chain_encrypt(buf, k, iv)
    return buf


def decipher_core(buf, N, C, seed, R):
    P = 8 * C
    for rnd in range(R, 0, -1):
        k = np.frombuffer(kdf(seed, f"stream|{rnd}", buf.size), np.uint8)
        iv = kdf(seed, f"iv|{rnd}", 1)[0]
        buf = chain_decrypt(buf, k, iv)
        planes = bytes_to_planes(buf, N, C)
        for p in range(P):
            m = derive_matrix(seed, f"r{rnd}p{p}", N)
            im = invert_matrix(*m, N)
            planes[p] = affine_permute(planes[p], *im, N)
        buf = planes_to_bytes(planes, N, C)
    return buf


# ============================================================
# 七、图像预处理（补成方图，位平面按 N×N 处理）
# ============================================================

def _prepare(img):
    arr = np.asarray(img, dtype=np.uint8)
    if arr.ndim == 2:
        arr = arr[:, :, None]
    H, W, C = arr.shape
    N = max(H, W)
    if H != W:
        pad = np.zeros((N, N, C), np.uint8)
        pad[:H, :W] = arr
        arr = pad
    return arr, (H, W, C)


def _restore(buf, meta):
    H, W, C = meta
    N = max(H, W)
    arr = buf.reshape(N, N, C)[:H, :W]
    if C == 1:
        arr = arr[:, :, 0]
    return Image.fromarray(arr)


# ============================================================
# 八、容器封装：头部(元数据+种子密文+MAC) + 尾部(密图)
# ============================================================

def encrypt_image(img, pub, R=3, seed=None):
    arr, meta = _prepare(img)
    H, W, C = meta
    N = max(H, W)
    buf = arr.reshape(-1).copy()
    seed = seed if seed is not None else secrets.token_bytes(SEED_LEN)

    kenc = rsa_encrypt(pub, seed)                       # 公钥封装种子
    body = cipher_core(buf, N, C, seed, R).tobytes()    # 对称内核加密
    kmac = kdf(seed, 'mac', 32)
    params = struct.pack('>BIIBB', VERSION, H, W, C, R)
    mac = hmac.new(kmac, params + body, HASH).digest()

    header = MAGIC + params + struct.pack('>H', len(kenc)) + kenc + mac
    return header + body


def decrypt_image(blob, priv):
    if blob[:4] != MAGIC:
        raise ValueError('容器魔数错误')
    params = blob[4:4 + 11]
    ver, H, W, C, R = struct.unpack('>BIIBB', params)
    off = 4 + 11
    klen = struct.unpack('>H', blob[off:off + 2])[0]; off += 2
    kenc = blob[off:off + klen];                       off += klen
    mac = blob[off:off + 32];                          off += 32
    body = blob[off:]

    seed = rsa_decrypt(priv, kenc)                      # 私钥解封种子
    kmac = kdf(seed, 'mac', 32)
    if not hmac.compare_digest(mac, hmac.new(kmac, params + body, HASH).digest()):
        raise ValueError('MAC 校验失败，数据被篡改')

    N = max(H, W)
    buf = decipher_core(np.frombuffer(body, np.uint8).copy(), N, C, seed, R)
    return _restore(buf, (H, W, C))


def cipher_array(img, seed, R=3):
    """按给定种子返回密图字节数组（用于指标测试）"""
    arr, meta = _prepare(img)
    H, W, C = meta
    N = max(H, W)
    buf = arr.reshape(-1).copy()
    return cipher_core(buf, N, C, seed, R), meta

def extract_cipher_bytes(blob):
    """从容器里取出密文字节（跳过头部）"""
    off = 4 + 11
    klen = struct.unpack('>H', blob[off:off + 2])[0]
    off += 2 + klen + 32
    return np.frombuffer(blob[off:], np.uint8)


def save_cipher_image(cipher, meta, outpath):
    """把密文还原成像素存成图片（仅用于展示，解密不需要它）"""
    H, W, C = meta
    N = max(H, W)
    arr = cipher.reshape(N, N, C)[:H, :W]
    if C == 1:
        arr = arr[:, :, 0]
    Image.fromarray(arr).save(outpath)
    print('密图已保存:', outpath)

# ============================================================
# 九、安全性指标：NPCR / UACI / 相关性 / 信息熵
# ============================================================

def npcr_uaci(a, b):
    a = a.astype(np.int64); b = b.astype(np.int64)
    npcr = np.mean(a != b) * 100
    uaci = np.mean(np.abs(a - b) / 255.0) * 100
    return npcr, uaci


def correlation(img, direction='h'):
    a = np.asarray(img, dtype=np.float64)
    if a.ndim == 3:
        a = a.mean(axis=2)
    if direction == 'h':
        x, y = a[:, :-1].ravel(), a[:, 1:].ravel()
    elif direction == 'v':
        x, y = a[:-1, :].ravel(), a[1:, :].ravel()
    else:
        x, y = a[:-1, :-1].ravel(), a[1:, 1:].ravel()
    x = x - x.mean(); y = y - y.mean()
    den = math.sqrt((x * x).sum() * (y * y).sum())
    return (x * y).sum() / den if den else 0.0


def entropy(a):
    """单通道信息熵，理想值 8"""
    a = np.asarray(a).reshape(-1).astype(np.int64)
    _, counts = np.unique(a, return_counts=True)
    p = counts / counts.sum()
    return float(-(p * np.log2(p)).sum())


def entropy_img(img):
    """图像信息熵：彩色取三通道平均"""
    a = np.asarray(img)
    if a.ndim == 3:
        per = [entropy(a[:, :, c]) for c in range(a.shape[2])]
        return sum(per) / len(per), per
    return entropy(a), [entropy(a)]


def plot_histogram(cipher, meta, outpath):
    """画出密文的逐通道直方图"""
    H, W, C = meta
    N = max(H, W)

    cipher_arr = cipher.reshape(N, N, C)[:H, :W].reshape(-1,
  C).astype(np.int64)

    labels = ['R', 'G', 'B'] if C >= 3 else ['Gray']
    colors = ['r', 'g', 'b'] if C >= 3 else ['k']

    plt.figure(figsize=(7, 4.5))
    for ch in range(C):
        h = np.bincount(cipher_arr[:, ch], minlength=256)
        plt.plot(h, color=colors[ch % len(colors)], lw=1,
  label=labels[ch])

    plt.title('密文直方图（趋于均匀）')
    plt.xlim(0, 255)
    plt.xlabel('像素值')
    plt.ylabel('频数')
    plt.legend()
    plt.tight_layout()
    plt.savefig(outpath, dpi=110)
    plt.close()
    print('直方图已保存:', outpath)


# ============================================================
# 十、演示主程序
# ============================================================

def make_test_image(n=256):
    x = np.linspace(0, 255, n)
    xx, yy = np.meshgrid(x, x)
    img = np.stack([xx, yy, ((xx + yy) / 2)], axis=2).astype(np.uint8)
    cy, cx, rad = n // 2, n // 2, n // 5
    Y, X = np.ogrid[:n, :n]
    mask = (X - cx) ** 2 + (Y - cy) ** 2 <= rad ** 2
    img[mask] = [255, 255, 0]
    return Image.fromarray(img)


def main():
    base = os.path.dirname(os.path.abspath(__file__))

    priv = load_or_create_keys(os.path.join(base, 'rsa_key.pem'))  # 私钥对象
    pub = priv.public_key()                                        # 公钥对象
    print('密钥就绪')

    IMG_PATH = r"D:\CSDN\python\test.png"  # 填入图片路径
    img = Image.open(IMG_PATH).convert('RGB') if os.path.exists(IMG_PATH) else make_test_image(256)
    img.save(os.path.join(base, 'plain.png'))

    R = 3
    t = time.time()
    blob = encrypt_image(img, pub, R=R)
    meta = _prepare(img)[1]
    save_cipher_image(extract_cipher_bytes(blob), meta, os.path.join(base, 'cipher.png'))
    print('加密完成 %.2fs，容器 %d 字节' % (time.time() - t, len(blob)))
    open(os.path.join(base, 'cipher.icry'), 'wb').write(blob)

    t = time.time()
    rec = decrypt_image(blob, priv)
    print('解密完成 %.2fs' % (time.time() - t))
    rec.save(os.path.join(base, 'recovered.png'))
    ok = np.array_equal(np.asarray(img), np.asarray(rec))
    print('往返一致:', ok)
    if not ok:
        return

    # ---- 指标测试 ----
    seed = secrets.token_bytes(SEED_LEN)
    c1, meta = cipher_array(img, seed, R)

    # NPCR / UACI：明文改一个像素
    arr2 = np.asarray(img).copy()
    arr2[0, 0] = (int(arr2[0, 0, 0]) + 1) % 256
    c2, _ = cipher_array(Image.fromarray(arr2), seed, R)
    npcr, uaci = npcr_uaci(c1, c2)
    print('NPCR = %.4f%%  (期望≈99.6094%%)' % npcr)
    print('UACI = %.4f%%  (期望≈33.4635%%)' % uaci)

    # 密钥敏感性：种子改 1 bit
    s2 = bytearray(seed); s2[0] ^= 0x01
    c3, _ = cipher_array(img, bytes(s2), R)
    knpcr, _ = npcr_uaci(c1, c3)
    print('密钥敏感性 NPCR = %.4f%%' % knpcr)

    # 相关性
    N = max(meta[0], meta[1]); C = meta[2]
    cipher_img = c1.reshape(N, N, C)
    for d in ('h', 'v', 'd'):
        print('相关性 %s：明文 %+.4f  密文 %+.4f' % (
            d, correlation(img, d), correlation(cipher_img, d)))

    # 信息熵
    cipher_crop = cipher_img[:meta[0], :meta[1]]
    he_p, per_p = entropy_img(img)
    he_c, per_c = entropy_img(cipher_crop)
    print('信息熵：明文 %.4f → 密文 %.4f  (理想≈8.0000)' % (he_p, he_c))
    print('  明文各通道', ['%.4f' % v for v in per_p])
    print('  密文各通道', ['%.4f' % v for v in per_c])

    # 密文直方图
    plot_histogram(c1, meta, os.path.join(base, 'hist_cipher.png'))

    print('\n输出文件：plain.png / cipher.icry / recovered.png / hist_compare.png')


if __name__ == '__main__':
    main()