import type { MediaFileValidation } from './media-upload.types';

export const CLASS_MEDIA_MAX_BYTES = 10 * 1024 * 1024;
export const CLASS_MEDIA_ACCEPT = 'image/jpeg,image/png,image/webp,video/mp4,video/webm';

const allowedImageTypes = new Set(['image/jpeg', 'image/png', 'image/webp']);
const allowedVideoTypes = new Set(['video/mp4', 'video/webm']);

export function validateClassMediaFile(file: File): MediaFileValidation {
  const kind = allowedImageTypes.has(file.type)
    ? 'image'
    : allowedVideoTypes.has(file.type)
      ? 'video'
      : undefined;

  if (!kind) {
    return {
      valid: false,
      message: `${file.name}：仅支持 JPG、PNG、WebP、MP4 或 WebM`,
    };
  }

  if (file.size > CLASS_MEDIA_MAX_BYTES) {
    return { valid: false, message: `${file.name}：文件不能超过 10MB` };
  }

  if (file.size === 0) {
    return { valid: false, message: `${file.name}：文件内容为空` };
  }

  return { valid: true, kind };
}

export function formatMediaFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}
