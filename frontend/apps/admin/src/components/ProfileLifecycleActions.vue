<script setup lang="ts">
import { computed, ref } from 'vue'
import { PhPauseCircle, PhPlayCircle, PhTrash } from '@phosphor-icons/vue'
import { ApiError, peopleApi, type EntityStatus } from '@newyoga/api-client'

const props = defineProps<{
  kind: 'coach' | 'member'
  profileId: string
  status: EntityStatus
}>()
const emit = defineEmits<{ changed: []; deleted: [] }>()
const saving = ref(false)
const notice = ref('')
const isActive = computed(() => props.status === 'active')
const noun = computed(() => props.kind === 'coach' ? '教练' : '会员')

async function changeStatus() {
  if (saving.value) return
  const nextStatus: EntityStatus = isActive.value ? 'disabled' : 'active'
  const confirmed = window.confirm(isActive.value
    ? `停用${noun.value}业务档案后，账号仍可登录查看历史，但不能参与新课程或新业务。确认停用吗？`
    : `确认重新启用${noun.value}业务档案吗？`)
  if (!confirmed) return

  saving.value = true
  notice.value = ''
  try {
    if (props.kind === 'coach') {
      await peopleApi.setCoachStatus(props.profileId, nextStatus)
    } else {
      await peopleApi.setMemberStatus(props.profileId, nextStatus)
    }
    emit('changed')
  } catch (error) {
    notice.value = error instanceof ApiError ? error.message : '状态更新失败，请稍后重试。'
  } finally {
    saving.value = false
  }
}

async function deleteProfile() {
  if (saving.value) return
  const confirmed = window.confirm(`删除仅适用于没有课程、计划或历史记录的误建${noun.value}。删除后对应登录账号也会一并移除，且无法恢复。确认删除吗？`)
  if (!confirmed) return
  saving.value = true
  notice.value = ''
  try {
    if (props.kind === 'coach') {
      await peopleApi.deleteCoach(props.profileId)
    } else {
      await peopleApi.deleteMember(props.profileId)
    }
    emit('deleted')
  } catch (error) {
    notice.value = error instanceof ApiError ? error.message : '删除失败，请稍后重试。'
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <div class="lifecycle-action">
    <div class="lifecycle-buttons">
      <button
        type="button"
        :class="isActive ? 'disable-profile' : 'enable-profile'"
        :disabled="saving"
        @click="changeStatus"
      >
        <PhPauseCircle v-if="isActive" :size="17" />
        <PhPlayCircle v-else :size="17" />
        {{ saving ? '正在处理…' : isActive ? '停用档案' : '重新启用' }}
      </button>
      <button type="button" class="delete-profile" :disabled="saving" @click="deleteProfile">
        <PhTrash :size="16" />删除
      </button>
    </div>
    <p v-if="notice" role="alert">{{ notice }}</p>
  </div>
</template>

<style scoped>
.lifecycle-action{position:relative;width:100%}.lifecycle-buttons{display:grid;width:100%;grid-template-columns:minmax(0,1fr) 88px;gap:8px}.lifecycle-action button{display:inline-flex;height:40px;padding:0 13px;align-items:center;justify-content:center;gap:7px;border:1px solid #ddd;border-radius:10px;background:#fff;cursor:pointer;font-size:11px;font-weight:600;line-height:1;white-space:nowrap}.lifecycle-action .disable-profile{color:#9d3d36;border-color:#ead4d1;background:#fffafa}.lifecycle-action .enable-profile{color:#08765a;border-color:#cce8df;background:#f4fbf8}.lifecycle-action .delete-profile{color:#b42318;border-color:#f0c9c5;background:#fff}.lifecycle-action button:hover{filter:brightness(.985)}.lifecycle-action button:focus-visible{outline:2px solid #111;outline-offset:2px}.lifecycle-action button:disabled{opacity:.55;cursor:wait}.lifecycle-action p{position:absolute;z-index:3;top:46px;right:0;width:min(100%,300px);margin:0;padding:10px 12px;border:1px solid #eee;border-radius:10px;color:#8a3b35;background:#fff;box-shadow:0 8px 24px rgb(0 0 0/.08);font-size:12px}
</style>
