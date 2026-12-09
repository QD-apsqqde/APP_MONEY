import asyncio
import re
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

import edge_tts
import streamlit as st

from voice import organizer

VOICE = "ko-KR-SunHiNeural"
MAX_SCRIPT_LENGTH = 1200


def make_draft(source, template):
    sentences = [
        part.strip() for part in re.split(r"(?<=[.!?。！？])\s+|\n+", source)
        if part.strip()
    ]
    hooks = {
        "지식 요약": "오늘 알아볼 내용을 짧게 정리해 볼게요.",
        "해외 콘텐츠 소개": "해외에서 소개된 이야기를 하나 살펴볼까요?",
    }
    return "\n".join([hooks[template], *sentences[:4]])[:MAX_SCRIPT_LENGTH]


def timestamp(seconds):
    milliseconds = round(seconds * 1000)
    minutes, remainder = divmod(milliseconds, 60_000)
    hours, minutes = divmod(minutes, 60)
    seconds, milliseconds = divmod(remainder, 1000)
    return f"{hours:02}:{minutes:02}:{seconds:02},{milliseconds:03}"


async def synthesize(script, directory):
    speech = edge_tts.Communicate(script, VOICE, boundary="SentenceBoundary")
    captions = []
    with (directory / "voice.mp3").open("wb") as audio:
        async for chunk in speech.stream():
            if chunk["type"] == "audio":
                audio.write(chunk["data"])
            elif chunk["type"] == "SentenceBoundary":
                start = chunk["offset"] / 10_000_000
                end = (chunk["offset"] + chunk["duration"]) / 10_000_000
                caption = chunk["text"].strip()
                captions.append(f"{len(captions) + 1}\n{timestamp(start)} --> {timestamp(end)}\n{caption}\n")
    if not captions:
        raise RuntimeError("TTS 서비스에서 자막 타이밍을 받지 못했습니다.")
    (directory / "captions.srt").write_text("\n".join(captions), encoding="utf-8")


def render(script):
    with tempfile.TemporaryDirectory() as folder:
        directory = Path(folder)
        asyncio.run(synthesize(script, directory))
        subprocess.run(
            [
                "ffmpeg", "-nostdin", "-loglevel", "error",
                "-f", "lavfi", "-i", "color=c=0x11182A:s=1080x1920:r=30",
                "-i", "voice.mp3", "-vf",
                "subtitles=captions.srt:force_style='FontName=Noto Sans CJK KR,FontSize=20,Outline=2,Alignment=2,MarginV=55,MarginL=24,MarginR=24'",
                "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-shortest", "-movflags", "+faststart", "short.mp4",
            ],
            cwd=directory,
            check=True,
            capture_output=True,
            timeout=300,
        )
        return (directory / "short.mp4").read_bytes()


st.set_page_config(page_title="APP MONEY", page_icon="🎬")
page = st.sidebar.radio("메뉴", ["음성 비서", "쇼츠 제작"])
if page == "음성 비서":
    organizer()
    st.stop()
st.title("쇼츠 제작")
st.caption("소재 등록 → 대본 검토 → 영상 다운로드")

with st.form("source"):
    url = st.text_input("소재 URL")
    source = st.text_area("원문 또는 영상에서 정리한 내용", max_chars=8000)
    template = st.selectbox("대본 템플릿", ["지식 요약", "해외 콘텐츠 소개"])
    if st.form_submit_button("대본 초안 만들기"):
        try:
            parsed = urlsplit(url.strip())
            valid_url = parsed.scheme in {"http", "https"} and bool(parsed.hostname)
        except ValueError:
            valid_url = False
        if not valid_url or not source.strip():
            st.error("올바른 소재 URL과 원문 또는 요약을 입력해 주세요.")
        else:
            st.session_state.source_url = url.strip()
            st.session_state.script = make_draft(source.strip(), template)
            st.session_state.pop("output", None)

if "script" in st.session_state:
    st.subheader("대본 검토")
    st.text(f"출처  {st.session_state.source_url}")
    script = st.text_area("읽을 대본", key="script", max_chars=MAX_SCRIPT_LENGTH, height=220)
    if st.button("대본 승인 및 영상 생성", type="primary", disabled=not script.strip()):
        st.session_state.pop("output", None)
        try:
            with st.spinner("한국어 음성과 자막을 넣는 중입니다."):
                st.session_state.output = (script, render(script.strip()))
        except Exception:
            st.error("영상을 생성하지 못했습니다. 인터넷 연결, FFmpeg 및 한글 폰트를 확인한 뒤 다시 시도해 주세요.")
    output = st.session_state.get("output")
    if output and output[0] == script:
        st.download_button("MP4 다운로드", output[1], "short.mp4", "video/mp4")
