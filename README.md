# SystemMonitorX

Python + Tkinter + matplotlib 으로 만든 **실시간 시스템 모니터** 입니다.
CPU / RAM / 디스크 / 네트워크 사용량을 1초 단위로 갱신하고, 현재 실행 중인 프로세스 목록도 함께 보여 줍니다.

> 포트폴리오용으로 만든 작은 데스크톱 앱이라, 초보자가 코드를 한 번 훑어보면 흐름이 잡히도록 모듈을 작게 나눠 두었습니다.

---

## 화면 구성

| 영역 | 내용 |
| ---- | ---- |
| 좌측 | CPU / RAM / 디스크 / 네트워크 실시간 그래프 (최근 60초) |
| 우측 상단 | 현재 사용량 수치 |
| 우측 하단 | CPU 사용률 상위 프로세스 목록 (PID / 이름 / CPU% / MEM%) |

---

## 실행 방법

### 1. 사전 준비

- **Python 3.9 이상** 설치 (Windows 라면 [python.org](https://www.python.org/) 에서 받아 설치하고 *Add to PATH* 체크)
- (선택) Git 설치

### 2. 프로젝트 받기

```powershell
git clone https://github.com/<본인계정>/SystemMonitorX.git
cd SystemMonitorX
```

### 3. 가상환경 만들기 (권장)

```powershell
# Windows PowerShell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

```bash
# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### 4. 의존성 설치

```powershell
pip install -r requirements.txt
```

### 5. 실행

```powershell
python src/main.py
```

또는 **VSCode 에서 프로젝트 폴더를 연 뒤 F5** 키를 누르면 그대로 실행됩니다
(`.vscode/launch.json` 이 포함되어 있어 별도 설정이 필요 없습니다).

---

## 프로젝트 구조

```
SystemMonitorX/
├── src/
│   ├── __init__.py
│   ├── main.py        # 진입점 (Tk 윈도우 생성 후 mainloop)
│   ├── monitor.py     # psutil 호출 모음 (CPU/RAM/디스크/네트워크/프로세스)
│   └── gui.py         # Tkinter GUI + matplotlib 실시간 그래프
├── .vscode/
│   ├── launch.json    # F5 실행 설정
│   └── settings.json  # 파이썬 분석 경로 등
├── requirements.txt
├── .gitignore
└── README.md
```

### 책임 분리

- `monitor.py` — psutil 만 다룬다. GUI 코드를 모르고, 단순 값을 반환한다.
- `gui.py` — Tkinter 위젯 배치 + matplotlib `Figure` 임베드 + 1 초 주기 갱신 루프.
- `main.py` — 두 모듈을 잇는 진입점.

이렇게 분리해 두면 GUI 를 PyQt 같은 다른 툴킷으로 갈아끼울 때도 `monitor.py` 는 그대로 재사용할 수 있습니다.

---

## 사용 라이브러리

| 라이브러리 | 용도 |
| ---------- | ---- |
| [psutil](https://pypi.org/project/psutil/) | CPU/RAM/디스크/네트워크/프로세스 정보 수집 |
| [matplotlib](https://matplotlib.org/) | 실시간 라인 그래프 |
| tkinter | GUI (표준 라이브러리, 별도 설치 불필요) |

---

## 자주 만나는 문제

**Q. `ModuleNotFoundError: No module named 'psutil'`**
A. `pip install -r requirements.txt` 를 먼저 실행했는지 확인하세요. 가상환경을 만들었다면 활성화도 잊지 마시고요.

**Q. 그래프가 깨져 보입니다.**
A. matplotlib 백엔드가 자동 선택되지 않은 경우입니다. `src/gui.py` 상단에 이미 `matplotlib.use("TkAgg")` 가 들어 있으니, 그래도 문제가 있다면 matplotlib 버전을 업그레이드(`pip install -U matplotlib`)해 보세요.

**Q. 일부 프로세스가 목록에 안 보입니다.**
A. 권한이 없는 시스템 프로세스는 의도적으로 건너뜁니다 (`AccessDenied` 예외 처리). 관리자 권한으로 실행하면 더 많이 보입니다.

---

## 라이선스

개인 학습/포트폴리오 용도로 자유롭게 사용하세요.
