<template>
  <RouterView v-slot="{ Component, route }">
    <Transition name="app-route" mode="out-in">
      <component :is="Component" :key="String(route.name ?? route.path)" />
    </Transition>
  </RouterView>
</template>
