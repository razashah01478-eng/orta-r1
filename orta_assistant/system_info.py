"""
ORTA Assistant - System Information Tool (Phase 2)

Reports CPU, RAM, GPU, disk, and internet status. All best-effort:
missing optional packages (GPUtil) or unsupported platforms degrade to
a clear message instead of crashing.
"""

from __future__ import annotations

import platform
import socket

from logger_setup import get_logger

log = get_logger(__name__)


def _cpu_ram_disk() -> str:
    try:
        import psutil
    except ImportError:
        return "'pip install psutil' zaroori hai system info ke liye."

    cpu_percent = psutil.cpu_percent(interval=0.4)
    mem = psutil.virtual_memory()
    disk = psutil.disk_usage("/")

    lines = [
        f"CPU usage: {cpu_percent}%",
        f"RAM: {mem.percent}% used ({round(mem.used / (1024**3), 1)} GB / {round(mem.total / (1024**3), 1)} GB)",
        f"Disk: {disk.percent}% used ({round(disk.used / (1024**3), 1)} GB / {round(disk.total / (1024**3), 1)} GB)",
    ]
    return "\n".join(lines)


def _gpu_info() -> str:
    try:
        import GPUtil
        gpus = GPUtil.getGPUs()
        if not gpus:
            return "GPU: koi dedicated GPU detect nahi hui."
        parts = []
        for g in gpus:
            parts.append(f"{g.name}: {round(g.load * 100)}% load, {round(g.memoryUsed)}MB/{round(g.memoryTotal)}MB VRAM")
        return "GPU: " + "; ".join(parts)
    except ImportError:
        return "GPU: 'pip install gputil' se GPU stats bhi mil sakte hain (Nvidia only)."
    except Exception as e:
        return f"GPU: info nahi mil saka ({e})."


def internet_status() -> str:
    """Quick, dependency-free connectivity check (DNS + TCP connect)."""
    try:
        socket.setdefaulttimeout(3)
        socket.socket(socket.AF_INET, socket.SOCK_STREAM).connect(("8.8.8.8", 53))
        return "Ji sir, internet connection working hai."
    except OSError:
        return "Sir, internet connection nahi mil raha - dobara check karein."


def get_snapshot() -> dict:
    """Structured version of report() - same underlying data, but as
    JSON-friendly numbers instead of a spoken sentence, for the Flutter
    dashboard. Never raises: any missing optional dependency just
    yields None for that field instead of failing the whole snapshot."""
    snapshot: dict = {
        "os": f"{platform.system()} {platform.release()}",
        "cpu_percent": None,
        "ram_percent": None,
        "ram_used_gb": None,
        "ram_total_gb": None,
        "disk_percent": None,
        "disk_used_gb": None,
        "disk_total_gb": None,
        "gpu": None,
        "battery_percent": None,
        "internet_connected": None,
    }

    try:
        import psutil
        snapshot["cpu_percent"] = psutil.cpu_percent(interval=0.4)
        mem = psutil.virtual_memory()
        snapshot["ram_percent"] = mem.percent
        snapshot["ram_used_gb"] = round(mem.used / (1024**3), 1)
        snapshot["ram_total_gb"] = round(mem.total / (1024**3), 1)
        disk = psutil.disk_usage("/")
        snapshot["disk_percent"] = disk.percent
        snapshot["disk_used_gb"] = round(disk.used / (1024**3), 1)
        snapshot["disk_total_gb"] = round(disk.total / (1024**3), 1)
    except ImportError:
        pass

    try:
        import GPUtil
        gpus = GPUtil.getGPUs()
        if gpus:
            snapshot["gpu"] = [
                {"name": g.name, "load_percent": round(g.load * 100), "vram_used_mb": round(g.memoryUsed), "vram_total_mb": round(g.memoryTotal)}
                for g in gpus
            ]
    except Exception:
        pass

    try:
        import psutil
        batt = psutil.sensors_battery()
        if batt is not None:
            snapshot["battery_percent"] = batt.percent
    except Exception:
        pass

    try:
        socket.setdefaulttimeout(3)
        socket.socket(socket.AF_INET, socket.SOCK_STREAM).connect(("8.8.8.8", 53))
        snapshot["internet_connected"] = True
    except OSError:
        snapshot["internet_connected"] = False

    return snapshot


def report() -> str:
    """Full system snapshot: CPU / RAM / disk / GPU / battery / internet."""
    parts = [_cpu_ram_disk(), _gpu_info()]

    try:
        import commands
        parts.append(commands.battery_status())
    except Exception:
        pass

    parts.append(internet_status())
    parts.append(f"OS: {platform.system()} {platform.release()}")
    return "\n".join(parts)
