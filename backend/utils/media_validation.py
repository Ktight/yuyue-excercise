"""Content-level checks for uploaded training media."""

from django.conf import settings
from PIL import Image, UnidentifiedImageError


def open_image_with_limits(source):
    """Open an image with an explicit, deployment-configurable pixel ceiling."""
    Image.MAX_IMAGE_PIXELS = settings.MEDIA_MAX_IMAGE_PIXELS
    return Image.open(source)


def validate_image_content(uploaded_file, extension):
    expected_formats = {
        'gif': 'GIF',
        'jpeg': 'JPEG',
        'jpg': 'JPEG',
        'png': 'PNG',
        'webp': 'WEBP',
    }
    position = uploaded_file.tell()
    try:
        with open_image_with_limits(uploaded_file) as image:
            image.verify()
            if image.format != expected_formats.get(extension):
                raise ValueError(
                    'Image content does not match its file extension.'
                )
    except (
        Image.DecompressionBombError,
        OSError,
        SyntaxError,
        UnidentifiedImageError,
    ) as exc:
        raise ValueError('Image content is not readable.') from exc
    finally:
        uploaded_file.seek(position)


def validate_video_signature(uploaded_file, extension):
    position = uploaded_file.tell()
    header = uploaded_file.read(64)
    uploaded_file.seek(position)

    if extension in {'mp4', 'mov'}:
        valid = len(header) >= 12 and header[4:8] == b'ftyp'
    elif extension == 'avi':
        valid = (
            len(header) >= 12
            and header[:4] == b'RIFF'
            and header[8:12] == b'AVI '
        )
    elif extension in {'mkv', 'webm'}:
        valid = header.startswith(b'\x1aE\xdf\xa3')
    else:
        valid = False

    if not valid:
        raise ValueError('Video content does not match its supported container.')
