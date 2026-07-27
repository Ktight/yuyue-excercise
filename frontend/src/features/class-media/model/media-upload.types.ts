export type MediaKind = 'image' | 'video';

export type MediaUploadStatus = 'queued' | 'uploading' | 'attached' | 'failed';

export interface MediaUploadQueueItem {
  id: string;
  file: File;
  kind: MediaKind;
  previewUrl: string;
  status: MediaUploadStatus;
  error: string;
}

export interface MediaFileValidation {
  valid: boolean;
  kind?: MediaKind;
  message?: string;
}
