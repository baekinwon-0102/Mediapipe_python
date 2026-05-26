# MediaPipe 손 랜드마크 프로젝트 기록

마지막 업데이트: 2026-05-18

## 진행 지침

- 프로젝트 코드, 빌드 방식, 요구사항, 알려진 문제, 미해결 작업이 바뀌면 이 `log.md` 파일도 함께 최신 상태로 유지한다.
- 의미 있는 작업을 한 뒤에는 짧은 세션 기록을 추가해서, 이후 대화에서 기억이 불완전해도 이 문서를 보고 맥락을 복구할 수 있게 한다.
- 현재 작업 가정, 빌드 명령어, 오류 해결 내역, 남은 작업은 이 파일에 계속 보존한다.
- 실행 파일을 다시 만들기 전에는 현재 작업 폴더가 아래 위치인지 확인한다.
  `C:\Users\lbrlu\OneDrive\바탕 화면\mediapipe`
- 사용자가 명시적으로 요청하지 않으면 실행 파일을 다시 빌드하지 않는다.

## 프로젝트 비전

MediaPipe를 사용해 웹캠 영상에서 손 랜드마크를 실시간으로 인식하고, OpenCV 카메라 화면 위에 손의 점, 선, 좌표를 표시하는 Windows용 카메라 프로그램을 만든다.

사용자가 Enter 키를 누르면 현재 인식된 손 좌표를 DataFrame으로 변환한 뒤 JSON 파일로 저장할 수 있어야 한다.

이 프로그램은 아래 두 방식으로 사용할 수 있어야 한다.

- Python 스크립트: `mediapipe_test.py`
- Windows 단독 실행 파일: `dist\mediapipe_test.exe`
- macOS 준비 파일: `mac\mediapipe_mac.py`

## 높은 수준의 요구사항

- OpenCV로 웹캠을 사용한다.
- MediaPipe Hand Landmarker를 `LIVE_STREAM` 모드로 사용한다.
- 팔꿈치 좌표를 얻기 위해 MediaPipe Pose Landmarker를 함께 `LIVE_STREAM` 모드로 사용한다.
- 최대 두 손까지 인식한다.
- 카메라 프레임 위에 손 랜드마크 점, 연결선, 랜드마크 번호, 픽셀 좌표를 그린다.
- 카메라 프레임 위에 Pose Landmarker의 어깨, 팔꿈치, 손목 좌표와 팔 연결선을 함께 그린다.
- 좌우 반전된 카메라 화면 기준에 맞게 Left/Right 손 라벨을 보정해서 표시한다.
- OpenCV 창 오른쪽 위에 작은 키 안내 문구를 표시한다.
  - `ESC: 종료`
  - `ENTER: JSON 저장`
- 안내 문구의 한글이 `????`로 깨지지 않도록 PIL과 Windows 한글 폰트 `malgun.ttf`를 사용한다.
- Enter 키를 누르면 아래 흐름으로 저장한다.
  - 현재 MediaPipe 인식 결과를 pandas DataFrame으로 변환한다.
  - Windows 입력창으로 JSON 파일 이름을 입력받는다.
  - DataFrame을 JSON으로 저장한다.
  - 저장 옵션은 `orient="records"`, `force_ascii=False`, `indent=2`를 사용한다.
- ESC 키를 누르면 반복문을 종료하고 OpenCV 창을 닫는다.
- 사용자가 요청하면 PyInstaller로 단일 `.exe` 실행 파일을 만든다.

## 현재 프로젝트 파일

- `mediapipe_test.py`: 메인 Python 소스 파일
- `mediapipe_mac.py`: `mediapipe_test.py`를 그대로 복사한 Mac용 분기 준비 파일
- `mac\`: macOS 실행과 빌드를 위한 전용 폴더
  - `mac\mediapipe_mac.py`: macOS용으로 조정한 소스 파일
  - `mac\hand_landmarker.task`: macOS 실행/빌드에 포함할 모델 파일
  - `mac\requirements_mac.txt`: macOS 설치 의존성 목록
  - `mac\run_mediapipe_mac.command`: macOS에서 Python 파일을 바로 실행하는 스크립트
  - `mac\build_mac.command`: macOS에서 PyInstaller 실행 파일을 만드는 스크립트
  - `mac\README_mac.md`: macOS 실행 안내 문서
- `hand_landmarker.task`: MediaPipe 손 랜드마크 모델 파일
- `pose_landmarker_lite.task`: MediaPipe 포즈 랜드마크 모델 파일. 현재 Windows 코드에서 어깨, 팔꿈치, 손목 좌표를 얻는 데 사용한다.
- `mediapipe_test.spec`: PyInstaller 빌드 중 생성되는 설정 파일
- `dist\mediapipe_test.exe`: 현재 실행 파일 빌드 결과물
- `build\`: PyInstaller 임시 빌드 폴더

현재 알려진 실행 파일:

- 경로: `C:\Users\lbrlu\OneDrive\바탕 화면\mediapipe\dist\mediapipe_test.exe`
- 마지막 빌드일: 2026-05-26 세션 중
- 대략적인 크기: 198 MB

## 전체 프로그램 흐름

1. Python 파일 또는 `.exe` 실행 파일로 프로그램을 시작한다.
2. `hand_landmarker.task`와 `pose_landmarker_lite.task` 모델 파일을 불러온다.
3. 웹캠 인덱스 `0`을 연다.
4. 카메라 프레임을 계속 읽는다.
5. 사용자가 거울처럼 볼 수 있도록 각 프레임을 좌우 반전한다.
6. OpenCV의 BGR 색상 순서를 MediaPipe가 사용하는 RGB 색상 순서로 변환한다.
7. `detect_async()`로 현재 프레임을 MediaPipe에 전달한다.
8. MediaPipe 콜백에서 최신 손 인식 결과를 `latest_hand_result`, 최신 포즈 인식 결과를 `latest_pose_result`에 저장한다.
9. 동시에 접근해도 데이터가 꼬이지 않도록 `threading.Lock`을 사용한다.
10. 손 랜드마크 점, 연결선, 좌표, 보정된 Left/Right 라벨과 어깨, 팔꿈치, 손목 포즈 좌표를 화면에 그린다.
11. PIL을 사용해 오른쪽 위 키 안내 문구를 그린다.
12. `cv2.imshow()`로 완성된 프레임을 보여준다.
13. ESC 키가 눌리면 프로그램을 종료한다.
14. Enter 키가 눌리면 아래 작업을 수행한다.
    - 현재 손 랜드마크 결과를 DataFrame으로 변환한다.
    - JSON 파일명을 입력받는다.
    - 손 좌표와 포즈 팔 좌표를 하나의 DataFrame으로 합친 뒤 JSON 파일로 저장한다.

## 중요한 구현 메모

- `resource_path()`는 일반 Python 실행과 PyInstaller 단일 실행 파일 실행을 모두 지원한다.
- 모델 파일은 한글 경로에서 MediaPipe가 직접 열지 못할 수 있으므로, `model_base_options()`에서 Python으로 모델 파일을 읽어 `model_asset_buffer`로 전달한다.
- `MPLBACKEND`는 `Agg`로 설정한다. MediaPipe가 내부적으로 matplotlib을 import하고, 현재 Python 환경의 tkinter가 깨져 있기 때문이다.
- `mirror_handedness()`는 `Left`와 `Right`를 서로 바꾼다. 카메라 프레임을 좌우 반전해서 보여주기 때문에 화면 기준의 손 방향을 맞추기 위한 처리다.
- `draw_key_guide()`는 `cv2.putText()` 대신 PIL을 사용한다. OpenCV 기본 글자 출력은 한글을 제대로 렌더링하지 못하기 때문이다.
- `ask_json_file_name()`은 tkinter 대신 PowerShell과 `Microsoft.VisualBasic.Interaction.InputBox`를 사용한다. 현재 Python 설치의 tkinter가 정상 동작하지 않기 때문이다.
- 실행 파일 빌드에는 반드시 `hand_landmarker.task`, `pose_landmarker_lite.task`, `mediapipe.tasks.c`를 포함해야 한다. 포함하지 않으면 아래 오류가 발생할 수 있다.
  `ModuleNotFoundError: No module named 'mediapipe.tasks.c'`
- Windows에서는 macOS용 바이너리(`dist/mediapipe_mac`)를 직접 만들 수 없다. macOS 실행 파일은 Mac에서 `mac/build_mac.command`를 실행해 생성한다.
- macOS용 `mediapipe_mac.py`는 Windows 전용 PowerShell 입력창 대신 AppleScript `osascript` 입력창을 사용한다.
- macOS용 `mediapipe_mac.py`는 Windows `malgun.ttf` 대신 macOS 한글 폰트 후보를 사용한다.
- macOS 카메라는 우선 `cv2.CAP_AVFOUNDATION` 백엔드로 열고, 실패하면 기본 `cv2.VideoCapture(0)`로 다시 시도한다.

## 빌드 명령어

아래 폴더에서 실행한다.

`C:\Users\lbrlu\OneDrive\바탕 화면\mediapipe`

```powershell
python -m PyInstaller --onefile --clean --noconfirm --name mediapipe_test --add-data "hand_landmarker.task;." --add-data "pose_landmarker_lite.task;." --collect-data mediapipe.tasks.c --collect-binaries mediapipe.tasks.c --hidden-import mediapipe.tasks.c --exclude-module torch --exclude-module torchvision --exclude-module torchaudio --exclude-module tensorflow .\mediapipe_test.py
```

빌드가 끝나면 실행 파일은 아래 위치에 생성된다.

```text
dist\mediapipe_test.exe
```

macOS용 실행 파일은 Mac에서 아래 명령으로 만든다.

```zsh
cd /path/to/mac
chmod +x build_mac.command run_mediapipe_mac.command
./build_mac.command
```

빌드가 끝나면 Mac 안에서 아래 위치에 실행 파일이 생성된다.

```text
mac/dist/mediapipe_mac
```

## 검증 명령어

Python 문법 확인:

```powershell
$env:PYTHONPYCACHEPREFIX="$env:TEMP\pycache_check"; python -m py_compile .\mediapipe_test.py
```

실행 파일이 즉시 종료되지 않는지 짧게 확인:

```powershell
$p = Start-Process -FilePath .\dist\mediapipe_test.exe -PassThru -WindowStyle Hidden
Start-Sleep -Seconds 10
if ($p.HasExited) { "exited:$($p.ExitCode)" } else { Stop-Process -Id $p.Id -Force; "started_without_immediate_crash" }
```

## 지금까지 완료한 작업

- MediaPipe와 OpenCV를 사용하는 손 랜드마크 인식 스크립트를 만들었다.
- MediaPipe `LIVE_STREAM` 모드의 비동기 결과를 처리하도록 구성했다.
- 손 랜드마크 점, 연결선, 랜드마크 번호, 좌표를 화면에 표시했다.
- 손 방향 라벨을 추가했다.
- 좌우 반전된 화면에서 Left/Right가 반대로 보이는 문제를 `mirror_handedness()`로 보정했다.
- Enter 키를 누르면 현재 좌표를 pandas DataFrame으로 변환하도록 했다.
- 파일명 입력창을 통해 JSON 저장 흐름을 추가했다.
- `.json` 확장자가 없으면 자동으로 붙도록 했다.
- ESC 키로 종료하는 동작을 추가했다.
- OpenCV 창 오른쪽 위에 키 안내 문구를 추가했다.
- 안내 문구의 한글이 깨지지 않도록 PIL로 렌더링하게 수정했다.
- 사라졌던 `hand_landmarker.task` 모델 파일을 다시 다운로드하고 복구했다.
- 비어 버렸던 `mediapipe_test.py`를 다시 만들었다.
- PyInstaller로 여러 차례 실행 파일을 빌드했다.
- 실행 파일 패키징 관련 문제를 해결했다.
  - MediaPipe가 필요로 하는 `matplotlib`을 포함했다.
  - `MPLBACKEND=Agg` 설정을 추가했다.
  - `mediapipe.tasks.c`와 `libmediapipe.dll`을 포함했다.
  - `torch`, `torchvision`, `torchaudio`, `tensorflow` 같은 무거운 선택 의존성은 제외했다.
- 최신 실행 파일이 즉시 오류 없이 시작되는 것을 확인했다.

## 알려진 문제와 결정사항

- 한글이 포함된 경로에서 Python 파일을 직접 실행하면 일부 환경에서 MediaPipe 모델 로딩 문제가 생길 수 있다. 현재 프로젝트 폴더는 `바탕 화면` 아래에 있지만, 최신 `.exe`는 번들 리소스를 사용하며 시작 테스트를 통과했다.
- 현재 Python 환경의 tkinter가 깨져 있으므로, Python을 복구하거나 재설치하기 전까지는 tkinter 입력창을 사용하지 않는다.
- PyInstaller 로그에 선택 의존성 때문에 tkinter 경고가 계속 보일 수 있다. 앱이 실제로 실패하지 않는다면 이 경고는 일단 허용한다.
- 앱은 웹캠 인덱스 `0`을 사용한다. 다른 카메라를 써야 하면 `cv2.VideoCapture(0)` 값을 바꾼다.
- `.exe` 파일은 MediaPipe, OpenCV, pandas, numpy, PIL, matplotlib 의존성을 포함하므로 크기가 크다.

## 미해결 작업

- 전체 사용자 흐름을 직접 수동 테스트한다.
  - exe 실행
  - 카메라 창 표시 확인
  - 한글 안내 문구 표시 확인
  - Left/Right 라벨 정확성 확인
  - Enter 입력 후 JSON 저장 확인
  - 저장된 JSON에 손 좌표 데이터가 들어 있는지 확인
  - ESC 입력 후 정상 종료 확인
- JSON 파일을 항상 전용 출력 폴더에 저장할지 결정한다.
- 화면에 표시되는 랜드마크 좌표가 너무 많아 복잡하면 표시 방식을 줄일지 결정한다.
- Python 스크립트 실행에서 모델 경로 문제가 계속 생기면 프로젝트를 영어 경로만 포함된 폴더로 옮길지 검토한다.
- 실행 파일 크기가 큰 문제가 되면 pandas를 제거하고 순수 Python JSON 저장 방식으로 바꿀지 검토한다.

## 세션 기록

### 2026-05-26

- 사용자가 현재 Python 코드를 Windows 실행 파일로 다시 빌드해달라고 요청했다.
- `log.md`의 최신 빌드 명령어에 따라 `hand_landmarker.task`와 `pose_landmarker_lite.task`를 모두 포함해 PyInstaller `--onefile` 빌드를 실행했다.
- 새 실행 파일이 `dist\mediapipe_test.exe`에 생성되었다.
  - 크기: 약 198 MB
  - 생성 시각: 2026-05-26 세션 중
- `dist\mediapipe_test.exe`를 10초간 실행했을 때 즉시 크래시 없이 시작됨을 확인했다.

- 사용자가 주요 코드 중 주석이 부족한 부분에 주석 추가를 요청했다.
- `mediapipe_test.py`의 Pose Landmarker 관련 상수, 모델 바이트 로딩, 포즈 결과 콜백, 포즈 팔 좌표 그리기, 손/포즈 DataFrame 병합 부분에 한국어 주석을 추가했다.
- `python -m py_compile .\mediapipe_test.py` 문법 검사를 통과했다.

- 사용자가 손 랜드마크 구조를 유지하면서 팔꿈치 좌표까지 얻는 1번 방식, 즉 Hand Landmarker 유지 + Pose Landmarker 추가를 요청했다.
- `mediapipe_test.py`에 Pose Landmarker를 추가했다.
  - `pose_landmarker_lite.task` 모델을 추가로 사용한다.
  - 손 결과는 `latest_hand_result`, 포즈 결과는 `latest_pose_result`에 따로 저장한다.
  - 화면에는 기존 손 랜드마크를 유지하면서 포즈의 어깨, 팔꿈치, 손목 랜드마크와 팔 연결선을 추가로 표시한다.
  - Enter 저장 시 JSON에는 `source` 컬럼으로 `hand`와 `pose`를 구분하고, pose 행에는 `left_elbow`, `right_elbow` 등 `landmark_name`을 함께 저장한다.
- 한글이 포함된 프로젝트 경로에서 MediaPipe가 모델 파일을 직접 열지 못하는 문제가 재현되어, 모델 경로 대신 `model_asset_buffer`로 모델 바이트를 전달하도록 수정했다.
- `pose_landmarker_lite.task`를 프로젝트 루트에 다운로드했다.
- `mediapipe_test.spec`의 `datas`에 `pose_landmarker_lite.task`를 추가했다.
- 검증 결과:
  - `python -m py_compile .\mediapipe_test.py` 통과.
  - Hand/Pose Landmarker 모델 초기화 테스트 통과.
  - `python .\mediapipe_test.py`를 10초간 실행했을 때 즉시 크래시 없이 시작됨을 확인했다.
- 이번 요청에서는 실행 파일 재빌드를 명시적으로 요청하지 않았으므로 `dist\mediapipe_test.exe`는 다시 빌드하지 않았다.

### 2026-05-18

- 사용자가 프로젝트 상태와 작업 이력을 오래 보존할 수 있는 기록 파일을 요청했다.
- 프로젝트 비전, 요구사항, 전체 흐름, 빌드 명령어, 알려진 문제, 완료한 작업을 보존하기 위해 `log.md`를 만들었다.
- 이후 사용자가 영어로 작성된 내용을 한국어로 바꾸길 요청했다.
- `log.md` 전체 내용을 한국어로 다시 정리했다.
- 사용자가 `mediapipe_test.py`를 그대로 복사한 `mediapipe_mac.py` 파일 생성을 요청했다.
- `mediapipe_mac.py`를 새로 만들고 원본과 내용이 같은지 확인했다.
- 사용자가 `mediapipe_mac.py`를 macOS에서 문제없이 실행할 수 있도록 `mac` 폴더 아래에 Mac용 실행 파일 준비 구성을 요청했다.
- Windows에서는 macOS용 바이너리를 직접 빌드할 수 없기 때문에, `mac` 폴더 아래에 Mac용 소스, 모델 파일, 의존성 목록, 실행 스크립트, PyInstaller 빌드 스크립트, 안내 문서를 추가했다.
- `mac\mediapipe_mac.py`를 macOS용으로 조정했다.
  - JSON 파일명 입력을 PowerShell 대신 AppleScript `osascript`로 받도록 변경했다.
  - 한글 안내 문구 렌더링에 macOS 한글 폰트를 사용하도록 변경했다.
  - 카메라를 `cv2.CAP_AVFOUNDATION`으로 먼저 열도록 변경했다.
  - Enter 키 처리를 `10`, `13` 둘 다 허용하도록 변경했다.
- `python -m py_compile .\mac\mediapipe_mac.py` 문법 검사를 통과했다.
