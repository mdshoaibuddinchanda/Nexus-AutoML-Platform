import platform
import subprocess

import psutil


class HardwareMonitor:
    @staticmethod
    def collect() -> dict:
        """Abstracts hardware collection away from individual Celery tasks."""
        gpu_info = None
        try:
            # Check for nvidia-smi safely without crashing
            res = subprocess.run(
                ["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"],
                capture_output=True,
                text=True,
            )
            if res.returncode == 0:
                gpu_info = res.stdout.strip()
        except FileNotFoundError:
            pass

        return {
            "os": platform.system(),
            "os_release": platform.release(),
            "cpu_cores": psutil.cpu_count(logical=True),
            "ram_total_gb": round(psutil.virtual_memory().total / (1024**3), 2),
            "gpu": gpu_info,
        }
