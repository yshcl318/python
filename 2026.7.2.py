import socket
import threading
import json
from datetime import datetime
import os
import time

# 脚本所在目录，报告输出到同文件夹
BASE_PATH = os.path.dirname(os.path.abspath(__file__))
REPORT_PATH = os.path.join(BASE_PATH, "port_scan_report.json")

# 完整端口-服务映射表（含邮件、VMware、Windows高危端口）
PORT_SERVICE_MAP = {
    21: "FTP文件传输",
    22: "SSH远程登录(高危)",
    25: "SMTP邮件发送服务",
    80: "HTTP网页服务",
    110: "POP3邮件接收服务",
    143: "IMAP邮件同步服务",
    443: "HTTPS加密网页",
    135: "Windows RPC(高危)",
    139: "SMB NetBIOS共享(高危)",
    445: "SMB文件共享(高危，永恒之蓝漏洞端口)",
    3306: "MySQL数据库(高危)",
    3389: "RDP远程桌面(高危)",
    6379: "Redis缓存(高危)",
    8080: "Web代理/后端服务",
    902: "VMware Workstation后台服务",
    912: "VMware认证代理服务"
}

# 终端简易端口名称映射
SIMPLE_SERVICE = {
    25: "SMTP",
    80: "HTTP",
    110: "POP3",
    143: "IMAP",
    443: "HTTPS",
    135: "MSRPC",
    445: "SMB",
    22: "SSH",
    3306: "MySQL",
    3389: "RDP",
    902: "VMware",
    912: "VMwareAuth"
}

scan_result = {
    "target_ip": "",
    "scan_time": "",
    "open_ports": []
}
lock = threading.Lock()

def scan_port(target_ip, port, timeout=0.3):
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        res = sock.connect_ex((target_ip, port))
        if res == 0:
            service = PORT_SERVICE_MAP.get(port, "未知自定义服务")
            risk = "高" if "高危" in service else "中" if port in [80,443,8080] else "低"
            info = {
                "port": port,
                "service": service,
                "risk": risk
            }
            with lock:
                scan_result["open_ports"].append(info)
        sock.close()
    except:
        pass

def start_scan(target_ip, start_p, end_p):
    scan_result["target_ip"] = target_ip
    threads = []
    print(f"[*] 开始扫描目标 {target_ip}，端口范围 {start_p}-{end_p} ...")
    for port in range(start_p, end_p+1):
        t = threading.Thread(target=scan_port, args=(target_ip, port))
        threads.append(t)
        t.start()
    for t in threads:
        t.join()
    print(f"[+] 端口探测完成")

def save_json_report():
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(scan_result, f, ensure_ascii=False, indent=4)
    print(f"[+] JSON检测报告已保存至: {REPORT_PATH}")

def print_console_report(used_time):
    # 格式化控制台输出报告
    print("\n============================================================")
    print("  开放端口扫描报告")
    print("============================================================")
    print(f"目标主机: {scan_result['target_ip']}")
    print(f"扫描时间: {scan_result['scan_time']}")
    print(f"耗时: {used_time:.2f} 秒")
    open_num = len(scan_result["open_ports"])
    print(f"发现开放端口数: {open_num}")
    print("------------------------------------------------------------")
    print(f"端口    服务")
    for item in scan_result["open_ports"]:
        p = item["port"]
        s_name = SIMPLE_SERVICE.get(p, "未知")
        print(f"{p:<6} {s_name}")
    print("============================================================\n")

if __name__ == "__main__":
    target = input("请输入待扫描目标IP：")
    s_port = int(input("输入起始端口："))
    e_port = int(input("输入结束端口："))

    start_time = time.time()
    scan_result["scan_time"] = datetime.now().isoformat()
    start_scan(target, s_port, e_port)
    end_time = time.time()
    cost = end_time - start_time

    # 打印终端可视化报告
    print_console_report(cost)
    # 输出JSON文件
    save_json_report()
