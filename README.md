# APP_MONEY

쇼츠 제작 프로토타입. 소재 URL과 원문 또는 요약을 등록하면 템플릿 초안을 만들 수 있습니다. 대본을 수정하고 승인하면 한국어 TTS와 자막을 넣은 1080×1920 MP4를 생성합니다. 영상은 다운로드한 후 직접 게시합니다.

## 실행

Python 3.10 이상, libass와 libx264를 지원하는 FFmpeg, Noto Sans CJK KR 폰트가 필요합니다. TTS 요청에는 인터넷 연결이 필요하며, 승인한 대본은 Microsoft Edge 온라인 음성 서비스로 전송됩니다.

```sh
python -m pip install 'streamlit>=1.40,<2' 'edge-tts>=7.2,<8'
python -m streamlit run app.py
```

## 현재 범위

URL은 출처로 표시됩니다. 초안은 입력한 텍스트에서 문장을 추려 만들며, 배경은 단색입니다. 편집 중인 대본과 영상은 현재 앱 세션에 보관됩니다. 자동 소재 수집, 배경 영상 합성, 가계부, 메모, 할 일은 후속 기능입니다.
