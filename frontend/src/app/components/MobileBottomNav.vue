<script setup lang="ts">
export interface MobileNavItem {
  key: string;
  label: string;
  icon: string;
  to: string;
}

defineProps<{
  items: MobileNavItem[];
  ariaLabel?: string;
}>();
</script>

<template>
  <nav class="mobile-bottom-nav" :aria-label="ariaLabel ?? '移动端主导航'">
    <RouterLink v-for="item in items" :key="item.key" class="mobile-bottom-nav__item" :to="item.to">
      <span class="mobile-bottom-nav__icon" aria-hidden="true">
        <svg v-if="item.key === 'home'" viewBox="0 0 24 24">
          <path d="m4 10 8-6 8 6v10h-6v-6h-4v6H4Z" />
        </svg>
        <svg v-else-if="item.key === 'courses'" viewBox="0 0 24 24">
          <path d="M5 4h11a3 3 0 0 1 3 3v13H8a3 3 0 0 1-3-3Zm0 0v13a3 3 0 0 1 3-3h11" />
        </svg>
        <svg v-else-if="item.key === 'bookings'" viewBox="0 0 24 24">
          <path d="M6 3v3m12-3v3M4 9h16M5 5h14a1 1 0 0 1 1 1v14H4V6a1 1 0 0 1 1-1Z" />
          <path d="m8 14 2 2 5-5" />
        </svg>
        <svg v-else-if="item.key === 'students'" viewBox="0 0 24 24">
          <circle cx="12" cy="8" r="3" />
          <path d="M6 20c0-4 2-6 6-6s6 2 6 6" />
        </svg>
        <svg v-else-if="item.key === 'records'" viewBox="0 0 24 24">
          <path d="M6 3h12v18H6Zm3 5h6m-6 4h6m-6 4h4" />
        </svg>
        <svg v-else-if="item.key === 'data'" viewBox="0 0 24 24">
          <path d="M5 20v-7h3v7Zm6 0V5h3v15Zm6 0V9h3v11Z" />
        </svg>
        <svg v-else viewBox="0 0 24 24">
          <circle cx="12" cy="8" r="3" />
          <path d="M6 20c0-4 2-6 6-6s6 2 6 6" />
        </svg>
      </span>
      <span>{{ item.label }}</span>
    </RouterLink>
  </nav>
</template>

<style scoped>
.mobile-bottom-nav {
  display: none;
}

@media (max-width: 768px) {
  .mobile-bottom-nav {
    position: fixed;
    right: 0;
    bottom: 0;
    left: 0;
    z-index: var(--z-sticky);
    display: grid;
    grid-template-columns: repeat(6, minmax(0, 1fr));
    min-height: var(--mobile-nav-height);
    padding: 6px max(8px, var(--safe-area-inset-right)) calc(5px + var(--safe-area-inset-bottom))
      max(8px, var(--safe-area-inset-left));
    background: color-mix(in srgb, var(--mobile-surface) 97%, transparent);
    border-top: 1px solid var(--mobile-border);
    box-shadow: 0 -8px 26px rgba(59, 42, 31, 0.05);
    backdrop-filter: blur(18px);
  }

  .mobile-bottom-nav__item {
    display: flex;
    min-width: 0;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 2px;
    min-height: 48px;
    padding: 2px;
    color: var(--mobile-text-muted);
    font-size: 10px;
    line-height: 1.2;
    text-decoration: none;
  }

  .mobile-bottom-nav__icon {
    display: grid;
    width: 24px;
    height: 24px;
    place-items: center;
    line-height: 1;
  }

  .mobile-bottom-nav__icon svg {
    width: 20px;
    height: 20px;
    fill: none;
    stroke: currentColor;
    stroke-width: 1.7;
    stroke-linecap: round;
    stroke-linejoin: round;
  }

  .mobile-bottom-nav__item.router-link-active {
    color: var(--mobile-nav-accent, #d7470b);
    font-weight: 650;
  }
}
</style>
