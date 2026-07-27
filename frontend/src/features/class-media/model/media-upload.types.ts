import type { AppMediaKind, AppUploadQueueItem, AppUploadStatus } from '@/app/components';

export type MediaKind = AppMediaKind;
export type MediaUploadStatus = AppUploadStatus;
export type MediaUploadQueueItem = AppUploadQueueItem;

export interface MediaFileValidation {
  valid: boolean;
  kind?: MediaKind;
  message?: string;
}
