"""Bounded multipart handling and structural media content detection."""

from pathlib import PurePosixPath
import struct
import zlib

from django.core.files.uploadhandler import FileUploadHandler

from application.errors import ValidationError


class MediaFileTooLarge(ValidationError):
    code = "media_file_too_large"
    default_message = "媒体文件超过大小限制。"


class LimitedMediaUploadHandler(FileUploadHandler):
    def __init__(self, request, *, max_bytes):
        super().__init__(request)
        self.max_bytes = max_bytes
        self.received = 0

    def receive_data_chunk(self, raw_data, start):
        self.received += len(raw_data)
        if self.received > self.max_bytes:
            raise MediaFileTooLarge()
        return raw_data

    def file_complete(self, file_size):
        return None


def clean_display_filename(value):
    name = PurePosixPath((value or "").replace("\\", "/")).name
    name = "".join(c for c in name if c >= " " and c != "\x7f").strip()
    return (name or "upload.bin")[:255]


def _invalid():
    raise ValidationError(code="invalid_media_file", message="媒体文件无效。")


def _read_exact(stream, size):
    value = stream.read(size)
    if len(value) != size:
        _invalid()
    return value


def _jpeg_marker(stream):
    if _read_exact(stream, 1) != b"\xff":
        _invalid()
    code = _read_exact(stream, 1)[0]
    while code == 0xFF:
        code = _read_exact(stream, 1)[0]
    if code == 0:
        _invalid()
    return code


def _validate_jpeg(stream):
    if _read_exact(stream, 2) != b"\xff\xd8":
        _invalid()
    saw_dqt = saw_dht = saw_frame = False
    while True:
        marker = _jpeg_marker(stream)
        if marker in {0xD8, 0xD9} or 0xD0 <= marker <= 0xD7:
            _invalid()
        length = int.from_bytes(_read_exact(stream, 2), "big")
        if length < 2:
            _invalid()
        body = _read_exact(stream, length - 2)
        if marker == 0xDB:
            saw_dqt = saw_dqt or len(body) >= 65
        elif marker == 0xC4:
            saw_dht = saw_dht or len(body) >= 18
        elif marker in {
            0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
            0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF,
        }:
            saw_frame = saw_frame or len(body) >= 9
        elif marker == 0xDA:
            if len(body) < 6 or not (saw_dqt and saw_dht and saw_frame):
                _invalid()
            break

    saw_entropy = False
    while True:
        value = stream.read(1)
        if not value:
            _invalid()
        if value != b"\xff":
            saw_entropy = True
            continue
        code = _read_exact(stream, 1)[0]
        while code == 0xFF:
            code = _read_exact(stream, 1)[0]
        if code == 0:
            saw_entropy = True
        elif 0xD0 <= code <= 0xD7:
            continue
        elif code == 0xD9:
            if not saw_entropy or stream.read(1):
                _invalid()
            return
        else:
            _invalid()


def _png_chunk(stream):
    length = int.from_bytes(_read_exact(stream, 4), "big")
    if length > 64 * 1024 * 1024:
        _invalid()
    kind = _read_exact(stream, 4)
    data = _read_exact(stream, length)
    expected_crc = int.from_bytes(_read_exact(stream, 4), "big")
    if zlib.crc32(kind + data) & 0xFFFFFFFF != expected_crc:
        _invalid()
    return kind, data


def _validate_png(stream):
    if _read_exact(stream, 8) != b"\x89PNG\r\n\x1a\n":
        _invalid()
    kind, ihdr = _png_chunk(stream)
    if kind != b"IHDR" or len(ihdr) != 13:
        _invalid()
    width, height = struct.unpack(">II", ihdr[:8])
    if width == 0 or height == 0:
        _invalid()
    saw_idat = False
    while True:
        kind, data = _png_chunk(stream)
        if kind == b"IDAT":
            saw_idat = True
        if kind == b"IEND":
            if data or not saw_idat or stream.read(1):
                _invalid()
            return


def _validate_webp(stream):
    if _read_exact(stream, 4) != b"RIFF":
        _invalid()
    riff_size = int.from_bytes(_read_exact(stream, 4), "little")
    if _read_exact(stream, 4) != b"WEBP" or riff_size < 18:
        _invalid()
    remaining = riff_size - 4
    saw_image = False
    while remaining:
        if remaining < 8:
            _invalid()
        kind = _read_exact(stream, 4)
        size = int.from_bytes(_read_exact(stream, 4), "little")
        padded = size + (size % 2)
        if 8 + padded > remaining:
            _invalid()
        body = _read_exact(stream, padded)
        if kind in {b"VP8 ", b"VP8L", b"VP8X"}:
            if size < 5 or (kind == b"VP8L" and body[:1] != b"/"):
                _invalid()
            saw_image = True
        remaining -= 8 + padded
    if not saw_image or stream.read(1):
        _invalid()


_MP4_BRANDS = {b"isom", b"iso2", b"mp41", b"mp42", b"avc1", b"M4V ", b"dash"}


def _validate_iso_bmff(stream):
    size = int.from_bytes(_read_exact(stream, 4), "big")
    if _read_exact(stream, 4) != b"ftyp" or size < 16 or size > 4096:
        _invalid()
    payload_size = size - 8
    if payload_size % 4:
        _invalid()
    payload = _read_exact(stream, payload_size)
    major = payload[:4]
    compatible = {
        payload[index:index + 4] for index in range(8, len(payload), 4)
    }
    brands = {major, *compatible}
    if major == b"qt  ":
        if brands != {b"qt  "}:
            _invalid()
        return "video/quicktime"
    if major not in _MP4_BRANDS or not brands.issubset(_MP4_BRANDS):
        _invalid()
    return "video/mp4"


def detect_media_content(upload, *, allowed_mime_types):
    position = upload.tell()
    declared = (getattr(upload, "content_type", "") or "").lower()
    try:
        prefix = upload.read(12)
        upload.seek(position)
        if prefix.startswith(b"\xff\xd8"):
            _validate_jpeg(upload)
            detected = ("image", "image/jpeg")
        elif prefix.startswith(b"\x89PNG\r\n\x1a\n"):
            _validate_png(upload)
            detected = ("image", "image/png")
        elif prefix[:4] == b"RIFF" and prefix[8:12] == b"WEBP":
            _validate_webp(upload)
            detected = ("image", "image/webp")
        elif prefix[4:8] == b"ftyp":
            detected = ("video", _validate_iso_bmff(upload))
        else:
            _invalid()
        if declared != detected[1] or declared not in allowed_mime_types:
            _invalid()
        return detected
    finally:
        upload.seek(position)
