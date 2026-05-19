# -*- coding: utf-8 -*-
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

# PyInstaller로 만든 exe에서 matplotlib이 tkinter 기반 백엔드를 찾지 않도록 설정한다.
os.environ.setdefault("MPLBACKEND", "Agg")

import cv2
import numpy as np
import pandas as pd
import mediapipe as mp
from PIL import Image, ImageDraw, ImageFont


def resource_path(relative_path: str) -> str:
    # py로 실행할 때와 exe로 실행할 때 모두 같은 방식으로 파일 경로를 찾는다.
    if hasattr(sys, "_MEIPASS"):
        # PyInstaller로 만든 exe에서는 임시 압축 해제 폴더(_MEIPASS)를 기준으로 찾는다.
        return str(Path(sys._MEIPASS) / relative_path)

    # 일반 py 파일 실행 시에는 현재 코드 파일이 있는 폴더를 기준으로 찾는다.
    return str(Path(__file__).resolve().parent / relative_path)


MODEL_PATH = resource_path("hand_landmarker.task")

BaseOptions = mp.tasks.BaseOptions
HandLandmarker = mp.tasks.vision.HandLandmarker
HandLandmarkerOptions = mp.tasks.vision.HandLandmarkerOptions
HandLandmarkerResult = mp.tasks.vision.HandLandmarkerResult
VisionRunningMode = mp.tasks.vision.RunningMode

# MediaPipe 손 랜드마크 21개 점을 선으로 이어 그리기 위한 연결 정보이다.
HAND_CONNECTIONS = [
    (0, 1),
    (1, 2),
    (2, 3),
    (3, 4),
    (0, 5),
    (5, 6),
    (6, 7),
    (7, 8),
    (5, 9),
    (9, 10),
    (10, 11),
    (11, 12),
    (9, 13),
    (13, 14),
    (14, 15),
    (15, 16),
    (13, 17),
    (17, 18),
    (18, 19),
    (19, 20),
    (0, 17),
]

latest_result = None
result_lock = threading.Lock()


def save_result(
    result: HandLandmarkerResult, output_image: mp.Image, timestamp_ms: int
) -> None:
    # LIVE_STREAM 모드에서 MediaPipe가 비동기로 반환한 최신 결과를 저장한다.
    global latest_result

    # 콜백 함수와 메인 반복문이 동시에 접근하므로 lock으로 안전하게 보호한다.
    with result_lock:
        latest_result = result


def mirror_handedness(handedness_name: str | None) -> str | None:
    # 좌우 반전된 카메라 화면 기준에 맞게 Left/Right 표시를 뒤집는다.
    if handedness_name == "Left":
        return "Right"
    if handedness_name == "Right":
        return "Left"
    return handedness_name


def draw_hand_landmarks(frame, result: HandLandmarkerResult) -> None:
    # 현재 프레임 위에 손 랜드마크 점, 연결선, 좌표, 손 방향을 표시한다.
    if not result or not result.hand_landmarks:
        return

    height, width, _ = frame.shape

    for hand_index, hand_landmarks in enumerate(result.hand_landmarks):
        points = []

        # MediaPipe의 정규화 좌표(0~1)를 OpenCV 화면 픽셀 좌표로 변환한다.
        for landmark in hand_landmarks:
            x = int(landmark.x * width)
            y = int(landmark.y * height)
            points.append((x, y))

        # 손가락 뼈대가 보이도록 각 랜드마크를 정해진 순서대로 선으로 연결한다.
        for start_idx, end_idx in HAND_CONNECTIONS:
            if start_idx < len(points) and end_idx < len(points):
                cv2.line(frame, points[start_idx], points[end_idx], (0, 255, 0), 2)

        # 각 랜드마크 위치에 점과 좌표 텍스트를 함께 표시한다.
        for landmark_id, (x, y) in enumerate(points):
            cv2.circle(frame, (x, y), 4, (0, 0, 255), -1)
            cv2.putText(
                frame,
                f"{landmark_id}:({x},{y})",
                (x + 6, y - 6),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.35,
                (255, 255, 255),
                1,
                cv2.LINE_AA,
            )

        # MediaPipe가 판단한 왼손/오른손 정보와 신뢰도를 손목 근처에 표시한다.
        if result.handedness and hand_index < len(result.handedness):
            handedness = result.handedness[hand_index][0]
            label = f"{mirror_handedness(handedness.category_name)} {handedness.score:.2f}"
            wrist_x, wrist_y = points[0]
            cv2.putText(
                frame,
                label,
                (wrist_x, wrist_y - 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 255),
                2,
                cv2.LINE_AA,
            )


def draw_key_guide(frame) -> None:
    # OpenCV 화면 오른쪽 위에 한글 안내 문구를 깨지지 않게 표시한다.
    guide_lines = ["ESC: \uc885\ub8cc", "ENTER: JSON \uc800\uc7a5"]
    font_path = Path("C:/Windows/Fonts/malgun.ttf")
    font_size = 18
    line_gap = 8
    margin = 12

    _, width, _ = frame.shape

    try:
        # OpenCV 기본 putText는 한글 표시가 약해서 PIL과 맑은 고딕 폰트를 사용한다.
        font = ImageFont.truetype(str(font_path), font_size)
    except OSError:
        font = ImageFont.load_default()

    # OpenCV(BGR) 이미지를 PIL(RGB) 이미지로 바꾼 뒤 한글 텍스트를 그린다.
    image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(image)

    for index, text in enumerate(guide_lines):
        left, top, right, bottom = draw.textbbox((0, 0), text, font=font)
        text_width = right - left
        text_height = bottom - top
        x = width - text_width - margin
        y = margin + index * (text_height + line_gap)

        draw.text(
            (x, y),
            text,
            font=font,
            fill=(255, 255, 255),
            stroke_width=2,
            stroke_fill=(0, 0, 0),
        )

    # PIL에서 그린 결과를 다시 OpenCV가 사용하는 BGR 형식으로 되돌린다.
    frame[:] = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)


def hand_landmarks_to_dataframe(result: HandLandmarkerResult) -> pd.DataFrame:
    # MediaPipe 손 인식 결과를 pandas DataFrame으로 변환한다.
    columns = ["hand_index", "handedness", "score", "landmark_id", "x", "y", "z"]
    rows = []

    # 손이 인식되지 않은 경우에도 같은 컬럼 구조의 빈 DataFrame을 반환한다.
    if not result or not result.hand_landmarks:
        return pd.DataFrame(columns=columns)

    for hand_index, hand_landmarks in enumerate(result.hand_landmarks):
        handedness_name = None
        handedness_score = None

        if result.handedness and hand_index < len(result.handedness):
            handedness = result.handedness[hand_index][0]
            handedness_name = mirror_handedness(handedness.category_name)
            handedness_score = handedness.score

        # 손 하나에 포함된 21개 랜드마크 좌표를 JSON 저장하기 쉬운 행 형태로 만든다.
        for landmark_id, landmark in enumerate(hand_landmarks):
            rows.append(
                {
                    "hand_index": hand_index,
                    "handedness": handedness_name,
                    "score": handedness_score,
                    "landmark_id": landmark_id,
                    "x": landmark.x,
                    "y": landmark.y,
                    "z": landmark.z,
                }
            )

    return pd.DataFrame(rows, columns=columns)


def ask_json_file_name() -> str:
    # Windows 입력창으로 JSON 파일명을 입력받는다.
    command = [
        "powershell",
        "-NoProfile",
        "-STA",
        "-Command",
        (
            "Add-Type -AssemblyName Microsoft.VisualBasic; "
            "[Console]::OutputEncoding = [System.Text.Encoding]::UTF8; "
            "$name = [Microsoft.VisualBasic.Interaction]::InputBox("
            "'저장할 JSON 파일 이름을 입력하세요.', 'JSON 파일 저장', ''); "
            "Write-Output $name"
        ),
    ]

    try:
        # PowerShell InputBox를 띄워 사용자가 저장할 JSON 파일 이름을 입력하게 한다.
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        return completed.stdout.strip()
    except OSError:
        # 입력창을 띄우지 못하는 환경에서는 터미널 입력으로 대신 받는다.
        return input("저장할 JSON 파일 이름을 입력하세요: ").strip()


def save_dataframe_to_json_with_name_input(df: pd.DataFrame) -> None:
    # 입력받은 파일명으로 현재 손 좌표 DataFrame을 JSON 파일로 저장한다.
    file_name = ask_json_file_name()

    if not file_name:
        print("JSON 저장이 취소되었습니다.")
        return

    file_path = Path(file_name.strip())
    if file_path.suffix.lower() != ".json":
        # 확장자를 입력하지 않아도 JSON 파일로 저장되도록 .json을 붙인다.
        file_path = file_path.with_suffix(".json")

    df.to_json(file_path, orient="records", force_ascii=False, indent=2)
    print(f"JSON 저장 완료: {file_path}")


def main() -> None:
    # 손 인식 모델 파일이 없으면 실행 초기에 바로 알려준다.
    if not Path(MODEL_PATH).exists():
        raise FileNotFoundError(f"모델 파일을 찾을 수 없습니다: {MODEL_PATH}")

    # LIVE_STREAM 모드는 카메라처럼 계속 들어오는 프레임을 비동기로 처리할 때 사용한다.
    options = HandLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=MODEL_PATH),
        running_mode=VisionRunningMode.LIVE_STREAM,
        num_hands=2,
        result_callback=save_result,
    )

    with HandLandmarker.create_from_options(options) as landmarker:
        # 0번 카메라를 열고, MediaPipe에 넘길 타임스탬프 기준 시간을 저장한다.
        cap = cv2.VideoCapture(0)

        # Open cv 화면 해상도 변경
        cap.set(cv2.CAP_PROP_FRAME_WIDTH,1280)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT,1024)

        start_time = time.time()

        while cap.isOpened():
            # 카메라에서 프레임을 한 장씩 읽어온다.
            success, frame = cap.read()
            if not success:
                break

            # 거울처럼 보이도록 좌우 반전하고, MediaPipe 입력에 맞게 RGB로 변환한다.
            frame = cv2.flip(frame, 1)
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
            timestamp_ms = int((time.time() - start_time) * 1000)

            # 현재 프레임을 비동기로 분석 요청한다. 결과는 save_result 콜백으로 들어온다.
            landmarker.detect_async(mp_image, timestamp_ms)

            # 가장 최근에 도착한 분석 결과를 안전하게 가져온다.
            with result_lock:
                result = latest_result

            # 화면에 손 랜드마크와 키 안내를 그린 뒤 창에 표시한다.
            draw_hand_landmarks(frame, result)
            draw_key_guide(frame)
            cv2.imshow("Hand Landmarker", frame)

            key = cv2.waitKey(1) & 0xFF
            if key == 27:
                break
            if key == 13:
                # ENTER를 누르면 현재 손 좌표를 DataFrame으로 바꾼 뒤 JSON으로 저장한다.
                df = hand_landmarks_to_dataframe(result)
                save_dataframe_to_json_with_name_input(df)

        # 카메라와 OpenCV 창을 정리한다.
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
