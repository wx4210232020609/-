"""Cloudflare Tunnel 自动保活脚本。
如果隧道断开，自动重连并记录最新 URL 到 tunnel_url.txt
"""
import subprocess
import time
import os
import re

DIR = os.path.dirname(os.path.abspath(__file__))
CLOUDFLARED = os.path.join(DIR, 'cloudflared.exe')
URL_FILE = os.path.join(DIR, 'tunnel_url.txt')


def get_current_url():
    """从 url 文件读取当前地址"""
    if os.path.exists(URL_FILE):
        with open(URL_FILE, 'r', encoding='utf-8') as f:
            return f.read().strip()
    return None


def start_tunnel():
    """启动 cloudflared 隧道，返回进程和 URL"""
    proc = subprocess.Popen(
        [CLOUDFLARED, 'tunnel', '--url', 'http://localhost:5001'],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, cwd=DIR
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
    current_url = get_current_url()
    if current_url:
        print(f'上次隧道地址: {current_url}')

    while True:
        print(f'[{time.strftime("%H:%M:%S")}] 启动 Cloudflare Tunnel...')
        proc, url = start_tunnel()

        if url:
            print(f'  公网地址: {url}')
            if url != current_url:
                with open(URL_FILE, 'w', encoding='utf-8') as f:
                    f.write(url)
                current_url = url
                print(f'  已保存到: {URL_FILE}')
        else:
            print('  未能获取 URL，30秒后重试...')
            if proc:
                proc.kill()
            time.sleep(30)
            continue

        # 等待进程结束
        proc.wait()
        print(f'  隧道断开，5秒后重连...')
        time.sleep(5)


if __name__ == '__main__':
    main()
