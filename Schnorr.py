#使用内置哈希库
import hashlib
import random

p=23 #大素数，为了方便设得比较小
q=11 #群阶
g=2 #生成元
x=7 #私钥
y=pow(g,x,p)
print("公共参数")
print(f"p={p},q={q},g={g}")
print(f"A的私钥 x={x},A的公钥 y={y}")

#交互式Schnorr
print("交互式Schnorr")

#承诺阶段
#A生成随机数
r=random.randint(1,q-1)
#计算t，并发给B
t=pow(g,r,p)
print(f"[A -> B] 承诺: A 选择随机数 r={r}, 计算并发送 t={t}")

#挑战阶段
#B生成随机数c，发给A
c=random.randint(1,q-1)
print(f"[B -> A] 挑战: B 选择随机数 c={c}, 发送给 A")

#响应阶段
#A计算响应值s，并发给B
s=(r+c*x)%q
print(f"[A -> B] 响应: A 计算 s = (r + c*x) mod q = {s}, 发送给 B")

#验证阶段
#B 计算 g^s mod p 和 t * y^c mod p
left_side=pow(g,s,p)
right_side=(t*pow(y,c,p))%p
print(f"[B 验证] 计算 g^s mod p = {left_side}")
print(f"[B 验证] 计算 t * y^c mod p = {right_side}")

if left_side==right_side:
    print("-> 验证成功！A 证明了ta知道私钥 x\n\n")
else:
    print("-> 验证失败！\n\n")


#非交互式Schnorr
print("非交互式Schnorr")

def hash_func(message: str, t: int) -> int:
    """
    模拟哈希函数 H(m || t)
    将消息和承诺值拼接后进行 SHA-256 哈希，并映射到 Z_q 范围内
    """
    data=f"{message}{t}".encode('utf-8')
    h=hashlib.sha256(data).hexdigest()
    # 将哈希值转为整数，并映射到 [1, q-1] 范围内作为挑战 c
    return (int(h,16)%(q-1))+1

#承诺阶段
message = "Hello World!"
print(f"待签名的消息 m: '{message}'")
#A生成随机数
r=random.randint(1,q-1)
#计算t，并发给B
t=pow(g,r,p)
#生成挑战c
c=hash_func(message,t)
#计算响应s
s=(r+c*x)%q
proof=(t,s)
print(f"[A 生成证明] 随机数 r={r}, 承诺 t={t}")
print(f"[A 生成证明] 哈希挑战 c={c}")
print(f"[A 生成证明] 响应 s={s}")
print(f"[A -> B] 发送证明 (t, s) = {proof}")

#验证阶段
print("[B 开始验证]")
#重新计算c
c_b=hash_func(message,t)
print(f"[B 验证] 重新计算哈希挑战 c'={c_b}")
# 检查 g^s ≡ t * y^c (mod p)
left_side=pow(g,s,p)
right_side=(t*pow(y,c_b,p))%p
print(f"[B 验证] 计算 g^s mod p = {left_side}")
print(f"[B 验证] 计算 t * y^c' mod p = {right_side}")
    
if left_side == right_side:
    print("-> 验证成功！签名有效。\n")
else:
    print("-> 验证失败！签名无效。\n")