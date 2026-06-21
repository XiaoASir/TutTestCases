# -*- coding: utf-8 -*-
"""
EXE 启动器 - 双击直接运行，自动打开浏览器
"""

import sys
import os
import threading
import webbrowser
import time
import socket


def get_base_dir():
    """获取资源目录（打包后为临时目录，开发时为脚本目录）"""
    if getattr(sys, 'frozen', False):
        return sys._MEIPASS
    return os.path.dirname(os.path.abspath(__file__))


def get_work_dir():
    """获取工作目录（exe所在目录）"""
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def find_free_port(start=5000, end=5100):
    """查找可用端口"""
    for port in range(start, end):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind(('127.0.0.1', port))
                return port
        except OSError:
            continue
    return start


def main():
    base_dir = get_base_dir()
    work_dir = get_work_dir()

    # 设置路径
    if base_dir not in sys.path:
        sys.path.insert(0, base_dir)
    os.chdir(work_dir)

    # 导入配置并覆盖路径
    import config
    config.BASE_DIR = work_dir
    config.UPLOAD_FOLDER = os.path.join(work_dir, 'uploads')
    config.OUTPUT_FOLDER = os.path.join(work_dir, 'output')

    # 确保目录存在
    os.makedirs(config.UPLOAD_FOLDER, exist_ok=True)
    os.makedirs(config.OUTPUT_FOLDER, exist_ok=True)

    # 查找可用端口
    port = find_free_port(config.FLASK_PORT)
    config.FLASK_PORT = port

    # 导入应用
    from app import app

    print()
    print("=" * 50)
    print("  PRD 测试用例生成器")
    print("=" * 50)
    print(f"  访问地址: http://localhost:{port}")
    print(f"  工作目录: {work_dir}")
    print(f"  桌面保存: 已启用")
    print("  浏览器将自动打开...")
    print("  关闭此窗口停止服务")
    print("=" * 50)
    print()

    def open_browser():
        time.sleep(2)
        webbrowser.open(f'http://localhost:{port}')

    threading.Thread(target=open_browser, daemon=True).start()

    try:
        app.run(host='127.0.0.1', port=port, debug=False, use_reloader=False)
    except KeyboardInterrupt:
        print("\n服务已停止")


if __name__ == '__main__':
    main()
