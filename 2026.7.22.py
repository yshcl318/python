A = 2683349182678714524247469512793476009861014781004924905484127480308161377768192868061561886577048646432382128960881487463427414176114486885830693959404989743229103516924432512724195654425703453612710310587164417035878308390676612592848750287387318129424195208623440294647817367740878211949147526287091298307480502897462279102572556822231669438279317474828479089719046386411971105448723910594710418093977044179949800373224354729179833393219827789389078869290217569511230868967647963089430594258815146362187250855166897553056073744582946148472068334167445499314471518357535261186318756327890016183228412253724
n = 117930806043507374325982291823027285148807239117987369609583515353889814856088099671454394340816761242974462268435911765045576377767711593100416932019831889059333166946263184861287975722954992219766493089630810876984781113645362450398009234556085330943125568377741065242183073882558834603430862598066786475299918395341014877416901185392905676043795425126968745185649565106322336954427505104906770493155723995382318346714944184577894150229037758434597242564815299174950147754426950251419204917376517360505024549691723683358170823416757973059354784142601436519500811159036795034676360028928301979780528294114933347127
c = 41971850275428383625653350824107291609587853887037624239544762751558838294718672159979929266922528917912189124713273673948051464226519605803745171340724343705832198554680196798623263806617998072496026019940476324971696928551159371970207365741517064295956376809297272541800647747885170905737868568000101029143923792003486793278197051326716680212726111099439262589341050943913401067673851885114314709706016622157285023272496793595281054074260451116213815934843317894898883215362289599366101018081513215120728297131352439066930452281829446586562062242527329672575620261776042653626411730955819001674118193293313612128

def is_prime(n):
    if n < 2:
        return False
    small_primes = [2,3,5,7,11,13,17,19,23,29,31,37,41,43,47,53,59,61,67,71,73,79,83,89,97]
    for p in small_primes:
        if n % p == 0:
            return n == p
    d = n - 1
    s = 0
    while d % 2 == 0:
        d //= 2
        s += 1
    for a in [2,3,5,7,11,13,17,19,23,29,31,37]:
        if a >= n:
            continue
        x = pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(s - 1):
            x = pow(x, 2, n)
            if x == n - 1:
                break
        else:
            return False
    return True

def next_prime(n):
    if n < 2:
        return 2
    if n % 2 == 0:
        n += 1
    else:
        n += 2
    while True:
        if is_prime(n):
            return n
        n += 2

def egcd(a, b):
    if a == 0:
        return (b, 0, 1)
    g, y, x = egcd(b % a, a)
    return (g, x - (b // a) * y, y)

def modinv(a, m):
    g, x, y = egcd(a, m)
    if g != 1:
        raise Exception('No inverse')
    return x % m

def long_to_bytes(n):
    if n == 0:
        return b'\x00'
    result = []
    while n > 0:
        result.append(n & 0xff)
        n >>= 8
    return bytes(result[::-1])

# 第1步：求 y (使用二分法)
print("第1步：求 y")
print("根据分析：A = y^316 + y + 1")

# 估算y的位数
digits = len(str(A))
y_digits = digits // 316 + 1
low = 10 ** (y_digits - 1)
high = 10 ** y_digits

print(f"y的位数估计: {y_digits}")
print(f"搜索范围: [{low}, {high}]")

y = None
# 二分查找
while low <= high:
    mid = (low + high) // 2
    val = pow(mid, 316) + mid + 1
    if val == A:
        y = mid
        print(f"找到 y = {y}")
        break
    elif val < A:
        low = mid + 1
    else:
        high = mid - 1

if y is None:
    print("未找到精确的 y，尝试在附近搜索...")
    # 用 high 作为近似
    y = high
    for dy in range(-1000, 1001):
        test_y = y + dy
        if test_y > 0 and pow(test_y, 316) + test_y + 1 == A:
            y = test_y
            print(f"找到 y = {y}")
            break

if y is None:
    print("无法找到 y")
    exit()

x = 1  # 因为前面分析得出 x=1
xy = x * y  # = y
print(f"x = {x}, y = {y}, xy = {xy}")

# 第2步：求 z
print("\n第2步：求 z")
print(f"n = next_prime(z*{xy}) * next_prime(z)")

# 估算 z
# z ≈ sqrt(n / xy)
# 用二分法求 z 的平方根
z_low = 1
z_high = 10 ** (len(str(n)) // 2 + 1)

print(f"z 搜索范围: [{z_low}, {z_high}]")

# 求 z 的近似值（二分法）
while z_low <= z_high:
    z_mid = (z_low + z_high) // 2
    val = z_mid * z_mid * xy
    if val == n:
        z_approx = z_mid
        break
    elif val < n:
        z_low = z_mid + 1
    else:
        z_high = z_mid - 1
else:
    z_approx = z_high

print(f"z 近似值: {z_approx}")

# 在 z_approx 附近搜索 q
print("搜索 q...")
found = False
search_range = 100000

for dz in range(-search_range, search_range + 1):
    q_candidate = z_approx + dz
    if q_candidate <= 0:
        continue
    if not is_prime(q_candidate):
        continue
    if n % q_candidate == 0:
        p = n // q_candidate
        if is_prime(p):
            print(f"成功找到！")
            print(f"q = {q_candidate}")
            print(f"p = {p}")
            q = q_candidate
            p = p
            found = True
            break

if not found:
    print("在范围内未找到，尝试扩大范围...")
    for dz in range(-1000000, 1000001):
        q_candidate = z_approx + dz
        if q_candidate <= 0:
            continue
        if not is_prime(q_candidate):
            continue
        if n % q_candidate == 0:
            p = n // q_candidate
            if is_prime(p):
                print(f"成功找到！")
                print(f"q = {q_candidate}")
                print(f"p = {p}")
                q = q_candidate
                p = p
                found = True
                break

if not found:
    print("分解失败")
    exit()

# 第3步：RSA解密
print("\n第3步：RSA解密")
e = 65537
phi = (p - 1) * (q - 1)
d = modinv(e, phi)
m = pow(c, d, n)

flag_bytes = long_to_bytes(m)
print(f"Flag: {flag_bytes}")

try:
    print(f"Flag (UTF-8): {flag_bytes.decode('utf-8')}")
except:
    print(f"Flag (hex): {flag_bytes.hex()}")