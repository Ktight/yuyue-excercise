import { ref } from 'vue'
import type { Coach, Course, Member, Venue } from '@newyoga/api-client'

export type EntityKind = 'courses' | 'members' | 'coaches' | 'venues'
export type EditableEntity = Course | Member | Coach | Venue | null

export const drawerOpen = ref(false)
export const drawerKind = ref<EntityKind>('members')
export const drawerMode = ref<'create' | 'edit'>('create')
export const drawerEntity = ref<EditableEntity>(null)
export const refreshToken = ref(0)
export const pageTitleOverride = ref('')
export const pageSubtitleOverride = ref('')

export function openEntityDrawer(kind: EntityKind, mode: 'create' | 'edit' = 'create', entity: EditableEntity = null) {
  drawerKind.value = kind
  drawerMode.value = mode
  drawerEntity.value = entity
  drawerOpen.value = true
}

export function closeEntityDrawer() {
  drawerOpen.value = false
  drawerEntity.value = null
}

export function notifyEntitySaved() {
  refreshToken.value += 1
  closeEntityDrawer()
}

export function setPageIdentity(title = '', subtitle = '') {
  pageTitleOverride.value = title
  pageSubtitleOverride.value = subtitle
}
