<script setup lang="ts">
defineProps<{
  /** 页面标题 */
  title?: string;
}>();

defineSlots<{
  default: [];
  'header-extra': [];
}>();
</script>

<template>
  <div class="app-page">
    <header v-if="title || $slots['header-extra']" class="app-page__header">
      <h1 v-if="title" class="app-page__title">{{ title }}</h1>
      <div v-if="$slots['header-extra']" class="app-page__extra">
        <slot name="header-extra" />
      </div>
    </header>
    <main class="app-page__body">
      <slot />
    </main>
  </div>
</template>

<style scoped>
.app-page {
  display: flex;
  flex-direction: column;
  min-height: 100%;
  padding: var(--page-padding-y) var(--page-padding-x) var(--space-12);
  width: 100%;
  max-width: var(--content-max-width);
  margin: 0 auto;
}

.app-page__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-4);
  margin-bottom: var(--space-5);
  padding-bottom: var(--space-4);
  border-bottom: 1px solid var(--color-border-light);
}

.app-page__title {
  margin: 0;
  font-size: clamp(var(--text-xl), 2vw, var(--text-3xl));
  font-weight: var(--font-bold);
  color: var(--color-text-primary);
}

.app-page__extra {
  flex-shrink: 0;
}

.app-page__body {
  flex: 1;
}

@media (max-width: 640px) {
  .app-page {
    padding: 0 16px calc(var(--mobile-nav-height) + 20px + var(--safe-area-inset-bottom));
    background: var(--mobile-surface);
  }

  .app-page__header {
    position: sticky;
    top: 0;
    z-index: calc(var(--z-sticky) - 1);
    min-height: var(--mobile-header-height);
    margin: 0 -16px 14px;
    padding: 0 16px;
    justify-content: center;
    background: color-mix(in srgb, var(--mobile-surface) 96%, transparent);
    border-bottom-color: var(--mobile-border);
    backdrop-filter: blur(14px);
  }

  .app-page__title {
    max-width: 60%;
    overflow: hidden;
    font-size: 16px;
    font-weight: 650;
    text-align: center;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .app-page__extra {
    position: absolute;
    right: 16px;
  }

  .app-page__extra :deep(a),
  .app-page__extra :deep(button) {
    padding: 6px 0;
    color: var(--color-brand);
    background: transparent;
    border: 0;
    font-size: 13px;
    font-weight: 600;
  }

  .app-page__body {
    min-width: 0;
  }

  .app-page__body :deep(.filters),
  .app-page__body :deep(.search) {
    display: grid;
    grid-template-columns: minmax(0, 1fr) auto;
    gap: 8px;
    margin-bottom: 14px;
  }

  .app-page__body :deep(.filters input),
  .app-page__body :deep(.search input) {
    grid-column: 1 / -1;
  }

  .app-page__body :deep(input),
  .app-page__body :deep(select) {
    min-width: 0;
    min-height: var(--mobile-control-height);
    padding: 9px 12px;
    color: var(--mobile-text);
    background: var(--mobile-surface);
    border: 1px solid var(--mobile-border);
    border-radius: 8px;
    outline: none;
  }

  .app-page__body :deep(input:focus),
  .app-page__body :deep(select:focus) {
    border-color: var(--color-brand);
    box-shadow: 0 0 0 3px color-mix(in srgb, var(--color-brand) 10%, transparent);
  }

  .app-page__body :deep(.filters button),
  .app-page__body :deep(.search button) {
    min-height: var(--mobile-control-height);
    padding: 8px 15px;
    color: #fff;
    background: var(--color-brand);
    border: 1px solid var(--color-brand);
    border-radius: 8px;
  }

  .app-page__body :deep(.form-card) {
    width: 100%;
    max-width: none;
    gap: 0;
    padding: 0;
    background: var(--mobile-surface);
    border: 0;
    border-radius: 0;
  }

  .app-page__body :deep(.form-card label) {
    gap: 7px;
    padding: 13px 0;
    color: var(--mobile-text);
    border-bottom: 1px solid var(--mobile-border);
    font-size: 13px;
    font-weight: 550;
  }

  .app-page__body :deep(.form-card input),
  .app-page__body :deep(.form-card select),
  .app-page__body :deep(.form-card textarea) {
    min-height: var(--mobile-control-height);
    width: 100%;
    background: var(--mobile-surface);
    border-color: var(--mobile-border);
  }

  .app-page__body :deep(.form-card button[type='submit']),
  .app-page__body :deep(.form-card > button:last-child) {
    position: sticky;
    bottom: calc(68px + var(--safe-area-inset-bottom));
    z-index: 2;
    width: 100%;
    min-height: 48px;
    margin-top: 26px;
    color: #fff;
    background: var(--color-brand);
    border: 1px solid var(--color-brand);
    border-radius: 7px;
    box-shadow: 0 8px 22px color-mix(in srgb, var(--color-brand) 16%, transparent);
  }

  .app-page__body :deep(dl) {
    display: grid;
    grid-template-columns: 88px minmax(0, 1fr);
    margin: 0 0 20px;
    padding: 4px 0;
    background: var(--mobile-surface);
    border-top: 1px solid var(--mobile-border);
  }

  .app-page__body :deep(dt),
  .app-page__body :deep(dd) {
    min-width: 0;
    margin: 0;
    padding: 13px 0;
    border-bottom: 1px solid var(--mobile-border);
    font-size: 13px;
  }

  .app-page__body :deep(dt) {
    color: var(--mobile-text-muted);
  }

  .app-page__body :deep(dd) {
    color: var(--mobile-text);
    text-align: right;
  }

  .app-page__body :deep(h2) {
    margin: 24px 0 10px;
    font-size: 15px;
    font-weight: 650;
  }
}
</style>
