#!/usr/bin/env python3
"""从 Android / iOS 设备采集日志到本地文件。

用法:
    # 采集指定应用的 logcat
    python collect_logs.py --package com.example.app -o app.log

    # 采集所有系统日志
    python collect_logs.py --type logcat -o system.log --buffer all

    # 采集 ANR traces
    python collect_logs.py --type anr -o anr_traces/

    # 采集 crash/dropbox 日志
    python collect_logs.py --type dropbox -o dropbox.log

    # 采集 iOS 设备系统日志 (需要 libimobiledevice)
    python collect_logs.py --ios -o ios_syslog.log

    # 采集 iOS 崩溃日志
    python collect_logs.py --ios --type crash -o ios_crashes/
"""

import argparse
import subprocess
import sys
import os
from datetime import datetime
from typing import Optional


def run_cmd(cmd: list[str], timeout: int = 60) -> subprocess.CompletedProcess:
    """运行命令并返回结果，失败时打印 stderr 并退出。"""
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        if result.returncode != 0 and result.stderr:
            print(f"[警告] {cmd[0]}: {result.stderr.strip()}", file=sys.stderr)
        return result
    except subprocess.TimeoutExpired:
        print(f"[错误] 命令超时 ({timeout}s): {' '.join(cmd)}", file=sys.stderr)
        sys.exit(1)
    except FileNotFoundError:
        print(f"[错误] 未找到命令 '{cmd[0]}'，请确认已安装对应工具。", file=sys.stderr)
        sys.exit(1)


def check_adb() -> bool:
    """检查 ADB 是否可用且有设备连接。"""
    result = run_cmd(["adb", "devices"])
    lines = [l for l in result.stdout.strip().split("\n") if l.strip() and "device" in l]
    devices = [l for l in lines if not l.startswith("*") and "\tdevice" in l]
    if not devices:
        print("[错误] 未检测到已连接的 Android 设备。请确认 USB 调试已开启。", file=sys.stderr)
        return False
    print(f"[信息] 已连接设备: {len(devices)} 台")
    for d in devices:
        print(f"  - {d.split()[0]}")
    return True


def collect_logcat(package: Optional[str], output: str, buffer: str = "main"):
    """采集 Android logcat 日志。"""
    check_adb()

    # 先清空缓冲区，确保拿到最新日志
    run_cmd(["adb", "logcat", "-c"])

    print(f"[信息] 正在采集 logcat 日志 (buffer={buffer})...")
    print(f"[信息] 按 Ctrl+C 停止采集。")

    cmd = ["adb", "logcat", "-b", buffer, "-v", "threadtime"]
    if package:
        # 先获取 pid
        pid_result = run_cmd(["adb", "shell", "pidof", package])
        pids = pid_result.stdout.strip().split()
        if pids:
            cmd.extend(["--pid", pids[0]])
            print(f"[信息] 过滤包名: {package} (pid={pids[0]})")
        else:
            print(f"[警告] 未找到包名 {package} 的进程，将采集全部日志。")

    try:
        with open(output, "w", encoding="utf-8") as f:
            proc = subprocess.Popen(cmd, stdout=f, stderr=subprocess.PIPE, text=True)
            print(f"[采集] 日志输出到: {output}")
            print(f"[采集] 文件大小: 实时写入中...")
            proc.wait()
    except KeyboardInterrupt:
        proc.terminate()
        print(f"\n[信息] 采集已停止。日志已保存到: {output}")

    size = os.path.getsize(output) if os.path.exists(output) else 0
    print(f"[完成] {output} ({size:,} bytes)")


def collect_anr(output_dir: str):
    """采集 ANR traces。"""
    check_adb()
    os.makedirs(output_dir, exist_ok=True)

    print("[信息] 正在拉取 ANR traces...")
    run_cmd(["adb", "pull", "/data/anr/", output_dir])
    print(f"[完成] ANR traces 已保存到: {output_dir}")


def collect_dropbox(output: str):
    """采集 DropBox 日志（crash、ANR 摘要等）。"""
    check_adb()

    print("[信息] 正在采集 DropBox 日志...")
    result = run_cmd(["adb", "shell", "dumpsys", "dropbox", "--print"])
    with open(output, "w", encoding="utf-8") as f:
        f.write(result.stdout)
    size = os.path.getsize(output)
    print(f"[完成] DropBox 日志已保存到: {output} ({size:,} bytes)")


def collect_bugreport(output: str):
    """采集完整 bugreport。"""
    check_adb()

    print("[信息] 正在生成 bugreport（可能需要 1-2 分钟）...")
    result = run_cmd(["adb", "bugreport", output], timeout=180)
    size = os.path.getsize(output) if os.path.exists(output) else 0
    print(f"[完成] bugreport 已保存到: {output} ({size:,} bytes)")


# --- iOS ---

def check_ios() -> bool:
    """检查 idevice_id 是否可用且有 iOS 设备连接。"""
    result = run_cmd(["idevice_id", "-l"])
    udids = [l.strip() for l in result.stdout.strip().split("\n") if l.strip()]
    if not udids:
        print("[错误] 未检测到已连接的 iOS 设备。", file=sys.stderr)
        return False
    print(f"[信息] 已连接 iOS 设备: {len(udids)} 台")
    for u in udids:
        print(f"  - {u}")
    return True


def collect_ios_syslog(output: str):
    """采集 iOS 系统日志。"""
    check_ios()

    print("[信息] 正在采集 iOS 系统日志...")
    print("[信息] 按 Ctrl+C 停止采集。")

    try:
        with open(output, "w", encoding="utf-8") as f:
            proc = subprocess.Popen(
                ["idevicesyslog"], stdout=f, stderr=subprocess.PIPE, text=True
            )
            proc.wait()
    except KeyboardInterrupt:
        proc.terminate()
        print(f"\n[信息] 采集已停止。")

    size = os.path.getsize(output) if os.path.exists(output) else 0
    print(f"[完成] {output} ({size:,} bytes)")


def collect_ios_crash(output_dir: str):
    """采集 iOS 崩溃日志。"""
    check_ios()
    os.makedirs(output_dir, exist_ok=True)

    print("[信息] 正在拉取 iOS 崩溃日志...")
    run_cmd(["idevicecrashreport", output_dir])
    print(f"[完成] 崩溃日志已保存到: {output_dir}")


def main():
    parser = argparse.ArgumentParser(
        description="从 Android / iOS 设备采集日志",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  %(prog)s --package com.example -o app.log
  %(prog)s --type logcat --buffer all -o system.log
  %(prog)s --type anr -o anr/
  %(prog)s --type dropbox -o crashes.log
  %(prog)s --type bugreport -o bugreport.zip
  %(prog)s --ios -o ios.log
  %(prog)s --ios --type crash -o ios_crashes/
        """,
    )
    parser.add_argument("--package", "-p", help="Android 应用包名（仅 logcat 模式）")
    parser.add_argument(
        "--type", "-t",
        choices=["logcat", "anr", "dropbox", "bugreport", "crash"],
        default="logcat",
        help="日志类型 (默认: logcat)",
    )
    parser.add_argument(
        "--buffer", "-b",
        choices=["main", "system", "events", "crash", "all"],
        default="main",
        help="logcat buffer (默认: main)",
    )
    parser.add_argument(
        "--output", "-o",
        default=None,
        help="输出文件路径 (logcat/anr/dropbox/bugreport 必填)",
    )
    parser.add_argument(
        "--ios",
        action="store_true",
        help="采集 iOS 设备日志（需要 libimobiledevice）",
    )

    args = parser.parse_args()

    if args.ios:
        if args.type == "crash":
            collect_ios_crash(args.output or "ios_crashes")
        else:
            output = args.output or f"ios_syslog_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
            collect_ios_syslog(output)
    else:
        if args.type == "logcat":
            output = args.output or f"logcat_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
            collect_logcat(args.package, output, args.buffer)
        elif args.type == "anr":
            output = args.output or "anr_traces"
            collect_anr(output)
        elif args.type == "dropbox":
            output = args.output or f"dropbox_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
            collect_dropbox(output)
        elif args.type == "bugreport":
            output = args.output or f"bugreport_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip"
            collect_bugreport(output)


if __name__ == "__main__":
    main()
