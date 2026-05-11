"""
Tkinter 기반 GUI.

좌측에는 자원별 실시간 그래프(CPU, RAM, 디스크, 네트워크)를,
우측에는 현재 수치 라벨과 프로세스 목록(Treeview)을 배치한다.
matplotlib Figure 를 FigureCanvasTkAgg 로 Tkinter 위젯에 임베드한다.
"""

import tkinter as tk
from tkinter import ttk
from collections import deque

import matplotlib
matplotlib.use("TkAgg")  # Tkinter 백엔드 강제 지정 (다른 backend 와 충돌 방지)

# matplotlib 기본 폰트는 한글 글리프가 없어 □□□ 로 깨진다.
# Windows 기본 한글 폰트(Malgun Gothic)를 지정하고, 음수 부호도 유니코드 대신
# ASCII 하이픈을 쓰도록 설정한다.
matplotlib.rcParams["font.family"] = ["Malgun Gothic", "AppleGothic", "NanumGothic", "DejaVu Sans"]
matplotlib.rcParams["axes.unicode_minus"] = False

from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from monitor import SystemMonitor


# 그래프에 보관할 샘플 개수. 60 개 * 1초 = 60초 분량.
HISTORY_LEN = 60

# 화면 갱신 주기(ms).
UPDATE_INTERVAL_MS = 1000


class SystemMonitorApp:
    """메인 윈도우를 구성하고 주기적으로 데이터를 갱신한다."""

    def __init__(self, root):
        self.root = root
        self.root.title("SystemMonitorX - 실시간 시스템 모니터")
        self.root.geometry("1100x700")

        self.monitor = SystemMonitor()

        # 그래프용 히스토리 버퍼.
        self.cpu_history = deque([0.0] * HISTORY_LEN, maxlen=HISTORY_LEN)
        self.ram_history = deque([0.0] * HISTORY_LEN, maxlen=HISTORY_LEN)
        self.disk_history = deque([0.0] * HISTORY_LEN, maxlen=HISTORY_LEN)
        self.net_sent_history = deque([0.0] * HISTORY_LEN, maxlen=HISTORY_LEN)
        self.net_recv_history = deque([0.0] * HISTORY_LEN, maxlen=HISTORY_LEN)

        self._build_layout()
        self._build_graphs()
        self._build_process_table()

        # 첫 갱신을 예약한다. 이후로는 자기 자신을 재예약(_update_loop)한다.
        self.root.after(UPDATE_INTERVAL_MS, self._update_loop)

    # ------------------------------------------------------------------
    # 레이아웃
    # ------------------------------------------------------------------
    def _build_layout(self):
        """좌(그래프) / 우(수치 + 프로세스 목록) 두 패널로 분리한다."""
        self.left_frame = ttk.Frame(self.root, padding=5)
        self.left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.right_frame = ttk.Frame(self.root, padding=5)
        self.right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=False)

        # 현재 값 표시 라벨들.
        stats_box = ttk.LabelFrame(self.right_frame, text="현재 사용량", padding=8)
        stats_box.pack(fill=tk.X, pady=(0, 8))

        self.cpu_label = ttk.Label(stats_box, text="CPU: -- %", font=("Segoe UI", 11))
        self.cpu_label.pack(anchor=tk.W)

        self.ram_label = ttk.Label(stats_box, text="RAM: -- %", font=("Segoe UI", 11))
        self.ram_label.pack(anchor=tk.W)

        self.disk_label = ttk.Label(stats_box, text="디스크: -- %", font=("Segoe UI", 11))
        self.disk_label.pack(anchor=tk.W)

        self.net_label = ttk.Label(stats_box, text="네트워크: ↓ -- KB/s  ↑ -- KB/s", font=("Segoe UI", 11))
        self.net_label.pack(anchor=tk.W)

    def _build_graphs(self):
        """matplotlib Figure 를 만들고 4 개의 subplot 을 좌측 프레임에 임베드."""
        self.figure = Figure(figsize=(7, 7), dpi=100)
        self.figure.subplots_adjust(hspace=0.6)

        self.ax_cpu = self.figure.add_subplot(4, 1, 1)
        self.ax_ram = self.figure.add_subplot(4, 1, 2)
        self.ax_disk = self.figure.add_subplot(4, 1, 3)
        self.ax_net = self.figure.add_subplot(4, 1, 4)

        # 각 축의 기본 형태(라벨/Y범위)는 한 번만 설정해 두면 충분.
        for ax, title in (
            (self.ax_cpu, "CPU 사용량 (%)"),
            (self.ax_ram, "RAM 사용량 (%)"),
            (self.ax_disk, "디스크 사용량 (%)"),
        ):
            ax.set_title(title, fontsize=10)
            ax.set_ylim(0, 100)
            ax.set_xlim(0, HISTORY_LEN - 1)
            ax.grid(True, alpha=0.3)

        self.ax_net.set_title("네트워크 속도 (KB/s)", fontsize=10)
        self.ax_net.set_xlim(0, HISTORY_LEN - 1)
        self.ax_net.grid(True, alpha=0.3)

        # Line2D 객체를 미리 만들어 두고 매 프레임 set_ydata 로 갱신한다.
        x = list(range(HISTORY_LEN))
        (self.cpu_line,) = self.ax_cpu.plot(x, list(self.cpu_history), color="#e74c3c")
        (self.ram_line,) = self.ax_ram.plot(x, list(self.ram_history), color="#3498db")
        (self.disk_line,) = self.ax_disk.plot(x, list(self.disk_history), color="#2ecc71")
        (self.net_sent_line,) = self.ax_net.plot(x, list(self.net_sent_history), color="#e67e22", label="송신")
        (self.net_recv_line,) = self.ax_net.plot(x, list(self.net_recv_history), color="#9b59b6", label="수신")
        self.ax_net.legend(loc="upper right", fontsize=8)

        self.canvas = FigureCanvasTkAgg(self.figure, master=self.left_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        self.canvas.draw()

    def _build_process_table(self):
        """CPU 사용률 상위 프로세스를 표시할 Treeview."""
        proc_box = ttk.LabelFrame(self.right_frame, text="프로세스 (CPU 사용률 상위)", padding=4)
        proc_box.pack(fill=tk.BOTH, expand=True)

        columns = ("pid", "name", "cpu", "memory")
        self.tree = ttk.Treeview(proc_box, columns=columns, show="headings", height=20)
        self.tree.heading("pid", text="PID")
        self.tree.heading("name", text="이름")
        self.tree.heading("cpu", text="CPU %")
        self.tree.heading("memory", text="MEM %")

        self.tree.column("pid", width=60, anchor=tk.E)
        self.tree.column("name", width=180, anchor=tk.W)
        self.tree.column("cpu", width=60, anchor=tk.E)
        self.tree.column("memory", width=60, anchor=tk.E)

        scrollbar = ttk.Scrollbar(proc_box, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    # ------------------------------------------------------------------
    # 갱신 루프
    # ------------------------------------------------------------------
    def _update_loop(self):
        """주기적으로 호출되어 라벨/그래프/프로세스 목록을 갱신."""
        try:
            self._refresh_metrics()
        finally:
            # 예외가 발생해도 다음 틱은 계속 예약해 둔다.
            self.root.after(UPDATE_INTERVAL_MS, self._update_loop)

    def _refresh_metrics(self):
        cpu = self.monitor.get_cpu_percent()
        mem = self.monitor.get_memory()
        disk = self.monitor.get_disk()
        net = self.monitor.get_network_speed()

        # 라벨 갱신.
        self.cpu_label.config(text=f"CPU: {cpu:5.1f} %")
        self.ram_label.config(
            text=f"RAM: {mem['percent']:5.1f} %  ({mem['used_gb']:.1f} / {mem['total_gb']:.1f} GB)"
        )
        self.disk_label.config(
            text=f"디스크: {disk['percent']:5.1f} %  ({disk['used_gb']:.1f} / {disk['total_gb']:.1f} GB)"
        )
        self.net_label.config(
            text=f"네트워크: ↓ {net['recv_kb']:7.1f} KB/s   ↑ {net['sent_kb']:7.1f} KB/s"
        )

        # 히스토리에 push.
        self.cpu_history.append(cpu)
        self.ram_history.append(mem["percent"])
        self.disk_history.append(disk["percent"])
        self.net_sent_history.append(net["sent_kb"])
        self.net_recv_history.append(net["recv_kb"])

        # Line 데이터 갱신.
        self.cpu_line.set_ydata(self.cpu_history)
        self.ram_line.set_ydata(self.ram_history)
        self.disk_line.set_ydata(self.disk_history)
        self.net_sent_line.set_ydata(self.net_sent_history)
        self.net_recv_line.set_ydata(self.net_recv_history)

        # 네트워크는 값 범위가 변동하므로 매번 autoscale.
        max_net = max(max(self.net_sent_history), max(self.net_recv_history), 1.0)
        self.ax_net.set_ylim(0, max_net * 1.2)

        self.canvas.draw_idle()

        # 프로세스 목록 갱신: 기존 행을 모두 지우고 다시 채운다.
        for row in self.tree.get_children():
            self.tree.delete(row)
        for proc in self.monitor.get_top_processes(limit=20):
            self.tree.insert(
                "",
                tk.END,
                values=(proc["pid"], proc["name"], f"{proc['cpu']:.1f}", f"{proc['memory']:.1f}"),
            )
