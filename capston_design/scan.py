"""카메라 사진 인식: 책 바코드(ISBN), 도서관 간판 글자(Tesseract OCR)"""
import difflib
import os
import re

import cv2
import pytesseract
from PIL import Image
from pyzbar.pyzbar import decode

from libraries import LIBRARY_NAMES

# 서버(Docker)에서는 TESSERACT_CMD=tesseract, 내 PC(Windows)에서는 기본 설치 경로
pytesseract.pytesseract.tesseract_cmd = os.environ.get('TESSERACT_CMD', r'C:\Program Files\Tesseract-OCR\tesseract.exe')


# ---------- 바코드 ----------

def extract_isbn_from_image(image):
    """사진 속 EAN-13 바코드에서 ISBN 13자리를 읽는다. 없으면 None."""
    barcodes = decode(image)
    for barcode in barcodes:
        barcode_data = barcode.data.decode('utf-8')
        barcode_type = barcode.type
        if barcode_type == 'EAN13' and len(barcode_data) == 13:
            return barcode_data
    return None


# ---------- 도서관 간판 글자 ----------

def normalize_text(text):
    """한글만 남기고 공백 제거"""
    text = re.sub(r'[^가-힣\s]', '', text)
    return text.replace(" ", "").strip()


def find_closest_library_name(normalized_text, threshold=0.6):
    """도서관 이름 중 가장 비슷한 것 (유사도 threshold 이상만)"""
    closest_match = None
    highest_similarity = 0
    for name in LIBRARY_NAMES:
        similarity = difflib.SequenceMatcher(None, normalized_text, name).ratio()
        if similarity > highest_similarity and similarity >= threshold:
            highest_similarity = similarity
            closest_match = name
    return closest_match


def preprocess_image(image):
    """노이즈 제거 → 흑백 → 이진화 (글자 인식률을 높이기 위해)"""
    blurred = cv2.bilateralFilter(image, d=9, sigmaColor=75, sigmaSpace=75)
    gray = cv2.cvtColor(blurred, cv2.COLOR_BGR2GRAY)
    _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return binary


def extract_library_name(image):
    """사진 속 간판에서 도서관 이름을 찾는다. 없으면 None."""
    processed_image = preprocess_image(image)
    pil_img = Image.fromarray(processed_image)
    text = pytesseract.image_to_string(pil_img, lang='kor', config='--psm 6')
    print(f"인식된 텍스트: {text}")

    normalized_text = normalize_text(text)
    print(f"정규화된 텍스트: {normalized_text}")

    detected_library = find_closest_library_name(normalized_text)

    if detected_library:
        print(f"인식된 도서관 이름: {detected_library}")
        return detected_library
    else:
        print("도서관 이름을 인식할 수 없습니다.")
        return None
