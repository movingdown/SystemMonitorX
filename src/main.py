"""
SystemMonitorX 진입점.

VSCode 의 Run 버튼이나 `python src/main.py` 로 실행하면 GUI 가 뜬다.
"""

import tkinter as tk

from gui import SystemMonitorApp


def main():
    root = tk.Tk()
    SystemMonitorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
