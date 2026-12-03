# import sys

# def fixed_lq(arr):
#     """固定 L 与固定 Q 的 LQ 对数"""
#     cnt_l = 0
#     ans = 0
#     for ch in arr:
#         if ch == 'L':
#             cnt_l += 1
#         elif ch == 'Q':
#             ans += cnt_l
#     return ans

# def build(arr):
#     n = len(arr)

#     # p[i] = arr[i..n-1] 中固定 Q 的个数（后缀）
#     p = [0] * (n + 1)
#     for i in range(n - 1, -1, -1):
#         p[i] = p[i + 1] + (1 if arr[i] == 'Q' else 0)

#     # q[i+1] = arr[0..i] 中固定 L 的个数（前缀），q[p] = 位置 p 之前的 L 数
#     q = [0] * (n + 1)
#     for i in range(n):
#         q[i + 1] = q[i] + (1 if arr[i] == 'L' else 0)

#     # 每个 ? 的 A（变 Q 收益）、B（变 L 收益）
#     A = []
#     B = []
#     for i in range(n):
#         if arr[i] == '?':
#             A.append(q[i])        # 前面固定 L 数
#             B.append(p[i + 1])    # 后面固定 Q 数
#     k = len(A)

#     # 前缀和
#     prefA = [0] * (k + 1)
#     prefB = [0] * (k + 1)
#     for i in range(k):
#         prefA[i + 1] = prefA[i] + A[i]
#         prefB[i + 1] = prefB[i] + B[i]

#     return k, prefA, prefB

# def printf(fixed,prefB,totalA,prefA,k):
#     best = 0
#     for i in range(k + 1):
#         val = fixed + prefB[i] + (totalA - prefA[i]) + i * (k - i)
#         if val > best:
#             best = val
#     print(best)

# def main():
#     data = sys.stdin.read().split()
#     if not data:
#         return
#     n = int(data[0])
#     arr = list(data[1])

#     fixed = fixed_lq(arr)
#     k, prefA, prefB = build(arr)
#     totalA = prefA[k]
#     printf(fixed,prefB,totalA,prefA,k)

# if __name__ == "__main__":
#     main()


import sys
from operator import itemgetter

def num(arr):
    i=0
    j=0
    for ch in arr:
        if ch=='L':
            i+=1
        elif ch=='Q':
            j+=i
    return j

def count(n,arr):
    l=[0]*(n+1)
    q=[0]*(n+1)
    for i in range(n):
        a=0
        if arr[i]=='L':
            a=1
        q[i+1]=q[i]+a
    for i in range(n-1,-1,-1):
        b=0
        if arr[i]=='Q':
            b=1
        l[i]=l[i+1]+b
    
    A=[]
    B=[]
    for i in range(n):
        if arr[i]=='?':
            A.append(q[i])
            B.append(l[i+1])
    k=len(A)

    L=[0]*(k+1)
    Q=[0]*(k+1)
    for i in range(k):
        L[i+1]=L[i]+A[i]
        Q[i+1]=Q[i]+B[i]
    return k,L,Q

def main():
    data=sys.stdin.read().split()
    n=int(data[0])
    arr=list(data[1])
    v1=num(arr)
    k,L,Q=count(n,arr)
    totalL=L[k]
    best=0
    for i in range(k+1):
        sum=v1+Q[i]+totalL-L[i]+i*(k-i)
        if best<sum:
            best=sum
    print(best)

if __name__=="__main__":
    main()