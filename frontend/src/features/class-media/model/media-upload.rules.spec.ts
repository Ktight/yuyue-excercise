import { describe, expect, it } from 'vitest';
import {
  CLASS_MEDIA_MAX_BYTES,
  formatMediaFileSize,
  validateClassMediaFile,
} from './media-upload.rules';

describe('class media upload rules', () => {
  it('accepts supported image and video formats', () => {
    expect(
      validateClassMediaFile(new File(['image'], 'pose.webp', { type: 'image/webp' })),
    ).toMatchObject({ valid: true, kind: 'image' });
    expect(
      validateClassMediaFile(new File(['video'], 'lesson.mp4', { type: 'video/mp4' })),
    ).toMatchObject({ valid: true, kind: 'video' });
  });

  it('rejects unsupported, empty and oversized files', () => {
    expect(
      validateClassMediaFile(new File(['document'], 'note.pdf', { type: 'application/pdf' })).valid,
    ).toBe(false);
    expect(validateClassMediaFile(new File([], 'empty.png', { type: 'image/png' })).valid).toBe(
      false,
    );
    const oversized = new File(['x'], 'large.jpg', { type: 'image/jpeg' });
    Object.defineProperty(oversized, 'size', { value: CLASS_MEDIA_MAX_BYTES + 1 });
    expect(validateClassMediaFile(oversized).valid).toBe(false);
  });

  it('formats sizes for the upload queue', () => {
    expect(formatMediaFileSize(512)).toBe('512 B');
    expect(formatMediaFileSize(2048)).toBe('2.0 KB');
    expect(formatMediaFileSize(2 * 1024 * 1024)).toBe('2.0 MB');
  });
});
