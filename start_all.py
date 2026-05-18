"""
一键启动脚本：同时启动后端服务器 + Cloudflare 公网隧道
隧道断开自动重连，URL 保存到 tunnel_url.txt
"""
import subprocess, time, os, re, sys

DIR = os.path.dirname(os.path.abspath(__file__))
URL_FILE = os.path.join(DIR, 'tools', 'tunnel_url.txt')


def run_server(script, desc):
    """启动 Flask 服务器"""
    proc = subprocess.Popen(
        [sys.executable, script],
        cwd=DIR,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )
    print(f'  {desc} PID={proc.pid}')
    return proc


def run_tunnel():
    """启动 cloudflared 隧道，返回 URL"""
    cloudflared = os.path.join(DIR, 'tools', 'cloudflared.exe')
    proc = subprocess.Popen(
        [cloudflared, 'tunnel', '--url', 'http://localhost:5001'],
        cwd=DIR,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True
    )
    url = None
    deadline = time.time() + 30
    for line in proc.stdout:
        match = re.search(r'https://[a-z0-9-]+\.trycloudflare\.com', line)
        if match:
            url = match.group(0)
            break
        if time.time() > deadline:
            break
    return proc, url


def main():
    # 1. 启动后端服务器
    print('启动后端服务...')
    https_proc = run_server('app.py', 'HTTPS(5000)')
    http_proc = run_server('http_server.py', 'HTTP(5001)')

    time.sleep(2)
    print('后端服务已启动')

    # 2. 启动定时菜谱采集（后台每小时检查一次）
    print('启动菜谱自动采集...')
    fetch_proc = subprocess.Popen(
        [sys.executable, 'tools/auto_fetch.py', '--loop', '--interval', '3600'],
        cwd=DIR, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )
    print(f'  采集服务 PID={fetch_proc.pid}（每小时检查新菜谱）')

    # 2. 启动隧道（自动重连）
    current_url = None
    if os.path.exists(URL_FILE):
        with open(URL_FILE, 'r') as f:
            current_url = f.read().strip()
        print(f'上次隧道地址: {current_url}')

    print('启动公网隧道（Cloudflare）...')
    while True:
        proc, url = run_tunnel()
        if url:
            print(f'\n========================================')
            print(f'  公网地址: {url}')
            print(f'========================================\n')
            if url != current_url:
                with open(URL_FILE, 'w') as f:
                    f.write(url)
                current_url = url
        else:
            print('[!] 获取隧道地址失败，15秒后重试...')
            if proc:
                proc.kill()
            time.sleep(15)
            continue

        # 等待隧道断开
        proc.wait()
        print(f'[{time.strftime("%H:%M:%S")}] 隧道断开，5秒后重连...')
        time.sleep(5)


if __name__ == '__main__':
    main()
