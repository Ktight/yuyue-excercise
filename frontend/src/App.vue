<template>
  <router-view v-slot="{ Component, route }">
    <transition :name="String(route.meta.transitionName || 'route-fade')" mode="out-in">
      <component :is="Component" :key="String(route.name || route.path)" />
    </transition>
  </router-view>
</template>
