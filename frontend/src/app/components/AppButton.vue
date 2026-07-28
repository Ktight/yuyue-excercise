<script setup lang="ts">
withDefaults(
  defineProps<{
    type?: 'button' | 'submit' | 'reset';
    variant?: 'primary' | 'secondary' | 'danger' | 'ghost';
    disabled?: boolean;
    loading?: boolean;
  }>(),
  { type: 'button', variant: 'primary', disabled: false, loading: false },
);
</script>

<template>
  <button
    class="app-button"
    :class="`app-button--${variant}`"
    :type="type"
    :disabled="disabled || loading"
    :aria-busy="loading"
  >
    <span v-if="loading" class="app-button__busy">
      <span class="app-button__spinner" aria-hidden="true" />
      处理中…
    </span>
    <slot v-else />
  </button>
</template>

<style scoped>
.app-button {
  min-height: 44px;
  padding: var(--space-2) var(--space-4);
  font: inherit;
  font-weight: 600;
  cursor: pointer;
  border: 1px solid transparent;
  border-radius: var(--radius-control);
  transition:
    background var(--duration-fast),
    border-color var(--duration-fast),
    transform var(--duration-fast);
}
.app-button:hover:not(:disabled) {
  transform: translateY(-1px);
}
.app-button__busy {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: var(--space-2);
}
.app-button__spinner {
  width: 1em;
  height: 1em;
  border: 2px solid currentColor;
  border-right-color: transparent;
  border-radius: var(--radius-full);
  animation: app-button-spin 700ms linear infinite;
}
@keyframes app-button-spin {
  to {
    transform: rotate(360deg);
  }
}
.app-button:disabled {
  cursor: not-allowed;
  opacity: 0.55;
}
.app-button--primary {
  color: var(--color-text-on-brand);
  background: var(--color-brand);
}
.app-button--primary:hover:not(:disabled) {
  background: var(--color-brand-hover);
}
.app-button--secondary {
  color: var(--color-brand);
  background: var(--color-surface);
  border-color: var(--color-brand);
}
.app-button--secondary:hover:not(:disabled) {
  background: var(--color-brand-light);
}
.app-button--danger {
  color: var(--color-text-on-brand);
  background: var(--color-danger);
}
.app-button--danger:hover:not(:disabled) {
  background: var(--color-error-600);
}
.app-button--ghost {
  color: var(--color-text-primary);
  background: transparent;
  border-color: var(--color-border);
}
</style>
