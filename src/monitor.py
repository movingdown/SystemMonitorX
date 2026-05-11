"""
시스템 자원 수집 모듈.

psutil 라이브러리를 감싸 CPU, RAM, 디스크, 네트워크, 프로세스 정보를 반환한다.
GUI 계층은 이 모듈만 호출하면 되며, psutil API를 직접 다루지 않는다.
"""

import psutil


class SystemMonitor:
    """psutil 호출을 모아둔 헬퍼 클래스."""

    def __init__(self):
        # 네트워크 사용량은 누적값이므로 직전 값을 저장해 두고
        # 차이를 계산해야 "초당 사용량"을 만들 수 있다.
        net = psutil.net_io_counters()
        self._last_bytes_sent = net.bytes_sent
        self._last_bytes_recv = net.bytes_recv

    # ----- CPU -----
    def get_cpu_percent(self):
        """전체 CPU 사용률(%)을 반환한다."""
        # interval=None 이면 직전 호출 이후의 평균값을 즉시 반환한다.
        return psutil.cpu_percent(interval=None)

    # ----- RAM -----
    def get_memory(self):
        """RAM 사용률(%)과 사용량/전체량(GB)을 dict 로 반환."""
        mem = psutil.virtual_memory()
        return {
            "percent": mem.percent,
            "used_gb": mem.used / (1024 ** 3),
            "total_gb": mem.total / (1024 ** 3),
        }

    # ----- 디스크 -----
    def get_disk(self):
        """시스템 드라이브(C:\\ 또는 /) 의 사용량 정보를 반환."""
        # Windows 는 C:\\, 그 외 OS 는 / 를 대표 경로로 사용한다.
        path = "C:\\" if psutil.WINDOWS else "/"
        disk = psutil.disk_usage(path)
        return {
            "percent": disk.percent,
            "used_gb": disk.used / (1024 ** 3),
            "total_gb": disk.total / (1024 ** 3),
        }

    # ----- 네트워크 -----
    def get_network_speed(self):
        """이전 호출 시점 대비 송수신 속도(KB/s)를 반환."""
        net = psutil.net_io_counters()
        sent_kb = (net.bytes_sent - self._last_bytes_sent) / 1024
        recv_kb = (net.bytes_recv - self._last_bytes_recv) / 1024
        self._last_bytes_sent = net.bytes_sent
        self._last_bytes_recv = net.bytes_recv
        return {"sent_kb": sent_kb, "recv_kb": recv_kb}

    # ----- 프로세스 -----
    def get_top_processes(self, limit=20):
        """CPU 사용률 상위 프로세스 목록을 반환."""
        processes = []
        for proc in psutil.process_iter(["pid", "name", "cpu_percent", "memory_percent"]):
            try:
                info = proc.info
                processes.append({
                    "pid": info["pid"],
                    "name": info["name"] or "(이름 없음)",
                    "cpu": info["cpu_percent"] or 0.0,
                    "memory": info["memory_percent"] or 0.0,
                })
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                # 종료되었거나 권한 부족인 프로세스는 건너뛴다.
                continue

        processes.sort(key=lambda p: p["cpu"], reverse=True)
        return processes[:limit]
