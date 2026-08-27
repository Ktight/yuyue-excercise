<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import { PhArrowsLeftRight, PhCheckCircle, PhWarningCircle } from '@phosphor-icons/vue'
import { ApiError, peopleApi, type Coach } from '@newyoga/api-client'

const props = defineProps<{ memberId: string; currentCoachId: string | null; memberAccountId: string | null }>()
const emit = defineEmits<{ changed: [] }>()
const coaches = ref<Coach[]>([])
const selectedCoachId = ref('')
const saving = ref(false)
const notice = ref('')

async function load() {
  coaches.value = await peopleApi.allCoaches()
  selectedCoachId.value = props.currentCoachId ?? ''
}
async function save() {
  if (!selectedCoachId.value || saving.value) return
  saving.value = true; notice.value = ''
  try {
    await peopleApi.assignMemberCoach(props.memberId, selectedCoachId.value)
    notice.value = '当前教练已更新，新建课程会立即按新归属显示该会员。'
    emit('changed')
  } catch (error) {
    notice.value = error instanceof ApiError ? error.message : '教练分配失败。'
  } finally { saving.value = false }
}
async function unassign() {
  if (!props.currentCoachId || saving.value) return
  saving.value = true; notice.value = ''
  try {
    await peopleApi.unassignMemberCoach(props.memberId)
    selectedCoachId.value = ''
    notice.value = '会员当前教练已解除。'
    emit('changed')
  } catch (error) {
    notice.value = error instanceof ApiError ? error.message : '解除教练失败。'
  } finally { saving.value = false }
}
onMounted(load)
watch([() => props.memberId, () => props.currentCoachId], load)
</script>

<template>
  <section class="panel relationship-panel">
    <div class="panel-title"><div><p class="eyebrow">COACH ASSIGNMENT</p><h2>当前教练</h2></div><PhArrowsLeftRight :size="20" /></div>
    <div v-if="!memberAccountId" class="assignment-warning"><PhWarningCircle :size="18"/><span>这是审核流程启用前创建的历史会员档案，尚未开通登录账号，因此暂不能分配当前教练。</span></div>
    <div class="assignment-form">
      <select v-model="selectedCoachId" :disabled="!memberAccountId || saving">
        <option value="">选择当前教练</option>
        <option v-for="coach in coaches.filter(item => item.status === 'active')" :key="coach.id" :value="coach.id" :disabled="!coach.account_id">
          {{ coach.name }} · #{{ coach.id }}{{ coach.account_id ? '' : '（未绑定账号）' }}
        </option>
      </select>
      <button type="button" :disabled="!memberAccountId || !selectedCoachId || selectedCoachId === currentCoachId || saving" @click="save">
        <PhCheckCircle :size="16" />保存分配
      </button>
      <button v-if="currentCoachId" type="button" class="assignment-remove" :disabled="saving" @click="unassign">解除</button>
    </div>
    <p class="assignment-help">课程只会显示给所选教练当前负责的正常会员；存在未完成课程时，后端会安全拒绝改派或解绑。</p>
    <p v-if="notice" class="assignment-notice" role="status">{{ notice }}</p>
  </section>
</template>

<style scoped>
.relationship-panel>.panel-title>svg{color:#999}.assignment-warning{display:flex;margin:16px 24px 0;padding:12px;align-items:center;gap:9px;border-radius:10px;color:#8a5a10;background:#fff8e8}.assignment-form{display:grid;margin:18px 24px 10px;grid-template-columns:minmax(0,1fr) auto auto;gap:8px}.assignment-form select{height:40px;padding:0 12px;border:1px solid #ddd;border-radius:10px;background:#fff}.assignment-form button{display:flex;height:40px;padding:0 14px;align-items:center;justify-content:center;gap:6px;border:0;border-radius:10px;color:#fff;background:#111}.assignment-form .assignment-remove{color:#555;background:#f1f1f2}.assignment-form button:disabled{opacity:.45}.assignment-help,.assignment-notice{margin:0 24px 18px;color:#888;font-size:10px}.assignment-notice{color:#444}@media(max-width:720px){.assignment-form{grid-template-columns:1fr}.assignment-form button{width:100%}}
</style>
