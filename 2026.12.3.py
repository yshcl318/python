import sys

def main():
    data=sys.stdin.read().split()
    n=int(data[0])
    for i in range(n):
        X = int(data[3*i+2])
        Y = int(data[3*i+3])
        if Y<X:
            print(0)
        else :
            print(Y-X+1)

if __name__=="__main__":
    main()