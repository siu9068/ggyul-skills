#!/usr/bin/env python3
"""05의 실행 화면 또는 디자인 원본 PNG로 Markdown 한 행을 만들고 발행 시 원본을 대조한다."""
import argparse
import base64
import hashlib
from html import escape
from pathlib import Path
import re
import struct
import zlib


SOURCES = ("실행 화면", "디자인 원본")


def png_size(data):
    """브라우저 디코딩 전에 PNG 청크와 픽셀 데이터의 무결성을 확인한다."""
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("05 PNG 원본 필요")
    pos, compressed = 8, bytearray()
    while pos + 12 <= len(data):
        size, kind = struct.unpack_from(">I4s", data, pos)
        end = pos + 8 + size
        if end + 4 > len(data) or zlib.crc32(data[pos+4:end]) != struct.unpack_from(">I", data, end)[0]:
            raise ValueError("05 PNG 청크 손상")
        if pos == 8:
            if kind != b"IHDR" or size != 13:
                raise ValueError("05 PNG 헤더 누락")
            w, h, depth, color, method, filt, interlace = struct.unpack_from(">IIBBBBB", data, pos + 8)
            channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}.get(color)
            depths = {0: (1, 2, 4, 8, 16), 3: (1, 2, 4, 8)}.get(color, (8, 16))
            if not w or not h or not channels or method or filt or interlace > 1 or depth not in depths:
                raise ValueError("05 PNG 헤더 오류")
            palette = False
        elif kind == b"PLTE":
            if palette or compressed or not size or size > 768 or size % 3 or color in (0, 4):
                raise ValueError("05 PNG 색상표 오류")
            palette = True
        elif kind == b"IDAT":
            if color == 3 and not palette:
                raise ValueError("05 PNG 색상표 누락")
            compressed.extend(data[pos+8:end])
        elif kind == b"IEND":
            if size or end + 4 != len(data) or not compressed:
                raise ValueError("05 PNG 본문 또는 종료 오류")
            # Adam7 파일은 각 패스마다 행 앞에 필터 바이트가 하나씩 붙는다.
            passes = [(0, 0, 1, 1)] if not interlace else [
                (0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8), (2, 0, 4, 4),
                (0, 2, 2, 4), (1, 0, 2, 2), (0, 1, 1, 2)]
            expected = sum((1 + (len(range(x, w, dx)) * depth * channels + 7) // 8) * len(range(y, h, dy))
                           for x, y, dx, dy in passes if x < w)
            stream = zlib.decompressobj()
            actual = 0
            try:
                while compressed:
                    actual += len(stream.decompress(compressed, 1024 * 1024))
                    if actual > expected:
                        break
                    compressed = stream.unconsumed_tail
            except zlib.error as error:
                raise ValueError("05 PNG 압축 데이터 손상") from error
            if not stream.eof or stream.unused_data or actual != expected:
                raise ValueError("05 PNG 픽셀 데이터 불일치")
            return w, h
        elif kind[:1].isupper():
            raise ValueError("05 PNG 필수 청크 오류")
        pos = end + 4
    raise ValueError("05 PNG 종료 누락")


def _capture(root, screen, state, role, source, image):
    if not re.fullmatch(r"SCR-[0-9]{3}", screen) or source not in SOURCES:
        raise ValueError("05 화면 ID 또는 출처 오류")
    if any(not s.strip() or len(s.splitlines()) != 1 or s != s.strip() for s in (state, role, image)):
        raise ValueError("05 상태, 역할과 이미지 경로는 한 줄씩 입력한다")
    path = Path(image)
    root = Path(root).resolve()
    if path.is_absolute() or ".." in path.parts or ":" in image or "\\" in image or path.suffix.lower() != ".png":
        raise ValueError("05 프로젝트 상대 경로의 PNG 필요")
    file = (root / path).resolve()
    if not file.is_relative_to(root) or not file.is_file():
        raise ValueError(f"05 프로젝트 안에 원본 없음 {image}")
    data = file.read_bytes()
    width, height = png_size(data)
    return [screen, state, role, f"{width}x{height}", source, image, hashlib.sha256(data).hexdigest()], data


def capture_row(root, screen, state, role, source, image):
    return _capture(root, screen, state, role, source, image)[0]


def capture_html(root, row):
    screen, state, role, size, source, image, digest = row
    actual, data = _capture(root, screen, state, role, source, image)
    if actual[3] != size or actual[6] != digest:
        raise ValueError(f"05 {screen} PNG 크기 또는 SHA256 불일치")
    width, height = size.split("x")
    alt = escape(f"{screen} {role} {state} {source}")
    return (f'<img data-screen="{screen}" alt="{alt}" width="{width}" height="{height}" '
            'style="display:block;max-width:100%;height:auto;margin:0 auto;break-inside:avoid" '
            f'src="data:image/png;base64,{base64.b64encode(data).decode("ascii")}">')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".")
    parser.add_argument("--screen", required=True)
    parser.add_argument("--state", required=True)
    parser.add_argument("--role", required=True)
    parser.add_argument("--source", required=True, choices=SOURCES)
    parser.add_argument("--image", required=True)
    try:
        row = capture_row(**vars(parser.parse_args()))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print("| " + " | ".join(value.replace("|", r"\|") for value in row) + " |")
