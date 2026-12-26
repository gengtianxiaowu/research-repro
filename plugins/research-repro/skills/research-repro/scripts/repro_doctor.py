#!/usr/bin/env python3
"""读取本机环境摘要。仅在指定探测选项时导入 PyTorch。"""
import argparse
from importlib import metadata
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys

PACKAGES = ("torch", "torchvision", "numpy", "opencv-python", "opencv-python-headless",
            "opencv-contrib-python", "Pillow", "matplotlib", "tensorboard", "h5py", "PyYAML", "scipy")
TOOLS = ("git", "conda", "ffmpeg", "nvidia-smi", "nvcc", "cl")
MARKER = "REPRO_TORCH_JSON="


def total_ram():
    try:
        if sys.platform == "win32":
            import ctypes

            class MemoryStatus(ctypes.Structure):
                _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong),
                            ("total", ctypes.c_ulonglong), ("remaining", ctypes.c_ulonglong * 6)]

            status = MemoryStatus()
            status.length = ctypes.sizeof(status)
            if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                return None
            size = status.total
        else:
            size = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
        return round(size / 2**30, 1) if size > 0 else None
    except (AttributeError, OSError, ValueError):
        return None


def package_versions():
    versions = {}
    for name in PACKAGES:
        try:
            versions[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            versions[name] = None
        except (OSError, ValueError, KeyError, TypeError):
            versions[name] = "unreadable"
    return versions


def torch_worker():
    # Keep native extension failures, verbose output and imports out of the report process.
    try:
        import torch
        available = bool(torch.cuda.is_available())
        devices = []
        if available:
            for index in range(torch.cuda.device_count()):
                props = torch.cuda.get_device_properties(index)
                devices.append({"name": props.name, "vram_gib": round(props.total_memory / 2**30, 1)})
        result = {"status": "ok", "version": str(torch.__version__),
                  "cuda_build": torch.version.cuda, "cuda_available": available,
                  "devices": devices}
    except Exception as exc:
        result = {"status": "error", "reason": type(exc).__name__}
    print(MARKER + json.dumps(result))


def probe_torch():
    try:
        process = subprocess.run(
            [sys.executable, "-B", str(Path(__file__).resolve()), "--torch-worker"],
            capture_output=True, timeout=30, check=False,
        )
    except subprocess.TimeoutExpired:
        return {"status": "error", "reason": "timeout"}
    except OSError as exc:
        return {"status": "error", "reason": type(exc).__name__}
    if process.returncode:
        return {"status": "error", "reason": f"exit {process.returncode}"}
    for line in reversed(process.stdout.splitlines()):
        if line.startswith(MARKER.encode()):
            try:
                result = json.loads(line[len(MARKER):])
                if isinstance(result, dict) and result.get("status") in ("ok", "error"):
                    return result
            except (ValueError, UnicodeError):
                break
    return {"status": "error", "reason": "no result"}


def collect(probe=False):
    cwd = Path.cwd()
    try:
        free = round(shutil.disk_usage(cwd).free / 2**30, 1)
    except OSError:
        free = None
    return {
        "os": platform.system(), "arch": platform.machine(), "python": platform.python_version(),
        "ram_gib": total_ram(), "disk_free_gib": free, "cwd_non_ascii": not str(cwd).isascii(),
        "tools": {name: bool(shutil.which(name)) for name in TOOLS},
        "packages": package_versions(),
        "torch_probe": probe_torch() if probe else {"status": "skipped"},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="只向标准输出写 JSON")
    parser.add_argument("--probe-torch", action="store_true", help="在子进程导入 torch 并检查 CUDA")
    parser.add_argument("--require-cuda", action="store_true", help="自动探测 torch，CUDA 不可用时退出码为 1")
    args = parser.parse_args()
    report = collect(args.probe_torch or args.require_cuda)
    result = report["torch_probe"]
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=True))
    else:
        print(f"{report['os']} {report['arch']} / Python {report['python']}")
        print(f"内存 {report['ram_gib']} GiB / 工作盘可用 {report['disk_free_gib']} GiB")
        print("PATH 工具", ", ".join(k for k, v in report["tools"].items() if v) or "未找到")
        print("包版本（- 表示未检出该发行包）")
        for name, version in report["packages"].items():
            print(f"  {name:<24} {version or '-'}")
        if result["status"] == "skipped":
            print("尚未导入 PyTorch。需要运行时检查可加 --probe-torch。")
        elif result["status"] == "error":
            print("PyTorch 探测失败", result["reason"], "请核对解释器、安装版本和本地导入错误。")
        else:
            print("PyTorch", result["version"], "CUDA 构建", result["cuda_build"])
            print("CUDA 可用", result["cuda_available"])
            for gpu in result["devices"]:
                print(" ", gpu["name"], gpu["vram_gib"], "GiB")
    return int(result["status"] == "error" or (args.require_cuda and not result.get("cuda_available")))


if __name__ == "__main__":
    if sys.argv[1:] == ["--torch-worker"]:
        torch_worker()
    else:
        for output in (sys.stdout, sys.stderr):
            if hasattr(output, "reconfigure"):
                output.reconfigure(encoding="utf-8", errors="backslashreplace")
        sys.exit(main())
