<script setup lang="ts">
export interface DemoAccount {
  role: string;
  scope: string;
  device: string;
  phone: string;
  accent: string;
}

defineProps<{ onSelect: (phone: string, password: string) => Promise<void> }>();

const password = '12345678';
const accounts: DemoAccount[] = [
  {
    role: '超级管理员',
    scope: '全平台运营与租户治理',
    device: '桌面端',
    phone: '13800000001',
    accent: 'platform',
  },
  {
    role: '公司管理员',
    scope: '本公司、旗下门店与团队',
    device: '桌面端',
    phone: '13800000004',
    accent: 'company',
  },
  {
    role: '门店管理员',
    scope: '本门店日常经营',
    device: '桌面端',
    phone: '13800000005',
    accent: 'store',
  },
  {
    role: '教练',
    scope: '课程、考勤与训练记录',
    device: '移动端',
    phone: '13800000002',
    accent: 'trainer',
  },
  {
    role: '学员',
    scope: '预约、训练与个人档案',
    device: '移动端',
    phone: '13800000003',
    accent: 'student',
  },
];
</script>

<template>
  <section class="demo-accounts" aria-labelledby="demo-accounts-title">
    <header>
      <p>INTERACTIVE PREVIEW</p>
      <h2 id="demo-accounts-title">选择演示身份</h2>
      <span>演示数据仅保存在本地 Mock 环境</span>
    </header>
    <div class="demo-accounts__grid">
      <button
        v-for="account in accounts"
        :key="account.phone"
        type="button"
        :class="`demo-accounts__item demo-accounts__item--${account.accent}`"
        @click="onSelect(account.phone, password)"
      >
        <span class="demo-accounts__device">{{ account.device }}</span>
        <strong>{{ account.role }}</strong>
        <small>{{ account.scope }}</small>
        <span class="demo-accounts__enter">进入预览 →</span>
      </button>
    </div>
  </section>
</template>

<style scoped>
.demo-accounts {
  display: grid;
  gap: var(--space-4);
  width: min(100%, 620px);
}
header p,
header h2,
header span {
  margin: 0;
}
header p {
  color: var(--color-brand);
  font-size: var(--text-xs);
  font-weight: var(--font-semibold);
  letter-spacing: 0.12em;
}
header h2 {
  margin: var(--space-1) 0;
}
header span {
  color: var(--color-text-tertiary);
  font-size: var(--text-sm);
}
.demo-accounts__grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: var(--space-3);
}
.demo-accounts__item {
  display: grid;
  min-height: 128px;
  gap: var(--space-1);
  padding: var(--space-4);
  color: var(--color-text-primary);
  text-align: left;
  cursor: pointer;
  background:
    linear-gradient(135deg, color-mix(in srgb, var(--demo-accent) 8%, white), transparent 52%),
    rgb(255 255 255 / 92%);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-xl);
  box-shadow: var(--shadow-sm);
  transition:
    transform var(--transition-fast),
    box-shadow var(--transition-fast);
}
.demo-accounts__item:hover {
  box-shadow: var(--shadow-md);
  transform: translateY(-2px);
}
.demo-accounts__item--platform {
  --demo-accent: #7152ad;
}
.demo-accounts__item--company {
  --demo-accent: #247b72;
}
.demo-accounts__item--store {
  --demo-accent: #d86a21;
}
.demo-accounts__item--trainer {
  --demo-accent: #173f38;
}
.demo-accounts__item--student {
  --demo-accent: #dc4f0b;
}
.demo-accounts__device {
  justify-self: start;
  padding: 2px 8px;
  color: var(--demo-accent);
  background: color-mix(in srgb, var(--demo-accent) 9%, white);
  border-radius: 999px;
  font-size: var(--text-xs);
}
.demo-accounts__item strong {
  font-size: var(--text-lg);
}
.demo-accounts__item small {
  color: var(--color-text-secondary);
}
.demo-accounts__enter {
  align-self: end;
  margin-top: var(--space-2);
  color: var(--demo-accent);
  font-size: var(--text-sm);
  font-weight: var(--font-semibold);
}
@media (max-width: 760px) {
  .demo-accounts__grid {
    grid-template-columns: 1fr;
  }
  .demo-accounts__item {
    min-height: 112px;
  }
}
</style>
