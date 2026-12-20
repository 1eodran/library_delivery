# 배포용 서버 이미지 (Render·Railway 등에서 이 폴더를 루트로 지정해 빌드)
FROM python:3.12-slim

# Tesseract(한국어) 글자 인식, zbar 바코드 인식, OpenCV에 필요한 시스템 라이브러리
RUN apt-get update && apt-get install -y --no-install-recommends \
        tesseract-ocr tesseract-ocr-kor libzbar0 libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt gunicorn

COPY . .

ENV TESSERACT_CMD=tesseract
# DATABASE_URL, KAKAO_REST_API_KEY, GROQ_API_KEY는 호스팅 서비스의 환경 변수로 넣는다.
# 혼잡도 위치·책 정보 캐시를 메모리에 두므로 프로세스는 1개, 대신 스레드로 동시 요청 처리
CMD gunicorn --bind 0.0.0.0:${PORT:-5500} --workers 1 --threads 8 --timeout 60 app:app
