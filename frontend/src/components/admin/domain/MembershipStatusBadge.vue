<script setup lang="ts">
import type { MembershipValidity } from '@/api/modules/members'
defineProps<{ status:MembershipValidity }>()
const labels={not_started:'未生效',active:'有效',expiring:'7 日内到期',expired:'已到期'}
</script>
<template><span class="membership-status" :class="status" :data-membership-status="status">{{labels[status]}}</span></template>
<style scoped>.membership-status{display:inline-flex;width:max-content;padding:4px 9px;border-radius:999px;color:#33704d;background:#e6f4eb;font-size:12px}.membership-status.not_started{color:#53627a;background:#eef2f7}.membership-status.expiring,.membership-status.expired{color:#9c4938;background:#fff0ec}</style>
