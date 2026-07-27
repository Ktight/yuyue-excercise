export type AppUploadStatus = 'queued' | 'uploading' | 'attached' | 'failed';
export type AppMediaKind = 'image' | 'video';

export interface AppUploadQueueItem {
  id: string;
  file: globalThis.File;
  kind: AppMediaKind;
  previewUrl: string;
  status: AppUploadStatus;
  error: string;
}
