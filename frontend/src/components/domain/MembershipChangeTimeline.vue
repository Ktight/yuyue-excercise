<script setup lang="ts">
import type { MembershipChange, MembershipSnapshot } from '@/api/modules/members'

defineProps<{ items: MembershipChange[] }>()

const labels: Record<MembershipChange['kind'], string> = {
  create: '创建权益', renew: '续期', replace: '换卡', balance_correction: '余额更正',
  attendance_deduction: '签到扣减', attendance_correction: '考勤更正',
}
function snapshot(value: MembershipSnapshot | null) {
  const kinds:Record<string,string>={count:'次卡',month:'月卡',quarter:'季卡',year:'年卡',stored_value:'储值卡'}
  return value ? `${kinds[value.kind]??'未知类型'}｜${value.starts_on} 至 ${value.expires_on}｜余额 ${value.balance}` : '无（首次创建）'
}
</script>

<template>
  <div class="timeline" aria-label="权益变更记录">
    <article v-for="item in items" :key="item.id" class="card">
      <h3>{{ labels[item.kind] ?? '未知类型' }}</h3>
      <p>{{ item.reason }}</p>
      <p><strong>变更前：</strong>{{ snapshot(item.before_snapshot) }}</p>
      <p><strong>变更后：</strong>{{ snapshot(item.after_snapshot) }}</p>
      <small>{{ item.actor.name }} · {{ item.operated_at }}</small>
    </article>
    <p v-if="!items.length">暂无权益变更记录</p>
  </div>
</template>
