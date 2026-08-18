<script setup lang="ts">
import { onMounted, onUnmounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { AUTHENTICATION_REQUIRED_EVENT } from '@newyoga/api-client'
import { useSessionStore } from './session'

const session = useSessionStore()
const route = useRoute()
const router = useRouter()

function redirectExpiredSession() {
  session.identity = null
  if (route.path !== '/login') void router.replace({ path: '/login', query: { reason: 'expired' } })
}

onMounted(async () => {
  window.addEventListener(AUTHENTICATION_REQUIRED_EVENT, redirectExpiredSession)
  await session.restore()
  if (!session.identity && route.path !== '/login') {
    await router.replace({ path: '/login', query: { reason: 'expired' } })
  } else if (session.identity && !session.identity.roles.includes('owner')) {
    await router.replace('/login')
  }
})

onUnmounted(() => window.removeEventListener(AUTHENTICATION_REQUIRED_EVENT, redirectExpiredSession))
</script>

<template><RouterView /></template>
