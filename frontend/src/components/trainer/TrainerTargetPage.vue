<script setup lang="ts">
withDefaults(defineProps<{
  pageId: string
  title: string
  eyebrow: string
  description: string
  sections: Array<{ title: string; detail: string }>
  rules?: string[]
  backTo?: string
}>(), { rules: () => [], backTo: '' })
</script>

<template>
  <section class="trainer-target-page" :data-page-id="pageId">
    <router-link v-if="backTo" class="back-link" :to="backTo" aria-label="返回上一层">← 返回</router-link>
    <header class="hero">
      <span class="eyebrow">{{ eyebrow }}</span>
      <h1>{{ title }}</h1>
      <p>{{ description }}</p>
      <span class="pending-pill">暂未开放</span>
    </header>

    <div class="pending-notice" role="status">
      <strong>目标流程已定义</strong>
      <span>功能正在开发中，页面暂不可操作，也不会生成或更改训练记录。</span>
    </div>

    <div class="section-grid">
      <article v-for="section in sections" :key="section.title" class="info-card">
        <span class="card-mark" aria-hidden="true"></span>
        <div><h2>{{ section.title }}</h2><p>{{ section.detail }}</p></div>
      </article>
    </div>

    <section v-if="rules.length" class="rules-card">
      <h2>权限与状态规则</h2>
      <ul><li v-for="rule in rules" :key="rule">{{ rule }}</li></ul>
    </section>
  </section>
</template>

<style scoped>
.trainer-target-page { width: min(100%, 980px); min-height: 100%; margin: 0 auto; padding: 28px 24px calc(96px + env(safe-area-inset-bottom)); overflow-x: hidden; color:#111; font-family:Inter,"Microsoft YaHei",sans-serif; }
.back-link { display: inline-flex; min-height: 44px; align-items: center; color: #111; font-weight: 600; }
.hero { position: relative; padding: 28px; overflow: hidden; border: 1px solid #e5e7eb; border-radius: 12px; background: #fff; }
.eyebrow { color: #6b7280; font-size: 12px; font-weight: 600; letter-spacing: .08em; }
h1 { margin: 8px 0; color: #111; font-size: clamp(28px,7vw,36px); font-weight:600; line-height: 1.15; letter-spacing:-.04em; }
.hero p { max-width: 560px; margin: 0; color: #747c8d; line-height: 1.75; }
.pending-pill { display: inline-flex; margin-top: 18px; padding: 6px 12px; border:1px solid #e5e7eb; border-radius: 999px; color: #6b7280; background: #f8f9fa; font-size: 12px; font-weight: 600; }
.pending-notice { display: grid; gap: 4px; margin: 16px 0; padding: 16px 18px; border-left: 3px solid #111; border-radius: 8px; background: #f8f9fa; color: #374151; }
.pending-notice span { color: #737d90; font-size: 13px; }
.section-grid { display: grid; gap: 12px; }
.info-card { display: grid; grid-template-columns: 10px 1fr; gap: 14px; padding: 20px; border: 1px solid #e5e7eb; border-radius: 12px; background: #fff; }
.card-mark { width: 8px; height: 8px; margin-top: 7px; border-radius: 50%; background: #111; }
h2 { margin: 0 0 6px; color: #252a34; font-size: 16px; }
.info-card p, .rules-card li { margin: 0; color: #747c8d; font-size: 14px; line-height: 1.65; }
.rules-card { margin-top: 14px; padding: 20px; border: 1px solid #e5e7eb; border-radius: 12px; background: #f8f9fa; }
.rules-card ul { display: grid; gap: 8px; margin: 10px 0 0; padding-left: 20px; }
@media (min-width: 900px) { .trainer-target-page { padding-top: 34px; } .section-grid { grid-template-columns: repeat(2,minmax(0,1fr)); } }
@media (max-width: 680px) { .trainer-target-page { padding:18px 14px calc(96px + env(safe-area-inset-bottom)); } .hero{padding:20px}.section-grid{grid-template-columns:1fr}.info-card{padding:16px} }
</style>
