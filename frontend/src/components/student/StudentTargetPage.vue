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
  <section class="student-target-page" :data-page-id="pageId">
    <router-link v-if="backTo" class="back-link" :to="backTo">← 返回</router-link>
    <header class="hero">
      <span class="eyebrow">{{ eyebrow }}</span>
      <h1>{{ title }}</h1>
      <p>{{ description }}</p>
      <span class="pending-pill">暂未开放</span>
    </header>
    <div class="pending-notice" role="status">
      <strong>页面位置已保留</strong>
      <span>功能正在开发中，页面暂不可操作，也不会生成预约、签到或训练记录。</span>
    </div>
    <div class="section-grid">
      <article v-for="section in sections" :key="section.title" class="info-card">
        <span class="card-mark" aria-hidden="true"></span>
        <div><h2>{{ section.title }}</h2><p>{{ section.detail }}</p></div>
      </article>
    </div>
    <section v-if="rules.length" class="rules-card"><h2>已冻结规则</h2><ul><li v-for="rule in rules" :key="rule">{{ rule }}</li></ul></section>
  </section>
</template>

<style scoped>
.student-target-page{width:min(100%,900px);min-height:100%;margin:0 auto;padding:28px 20px calc(100px + env(safe-area-inset-bottom));overflow-x:hidden;color:#17191d;font-family:Inter,"SF Pro Display","PingFang SC","Microsoft YaHei",sans-serif}
.back-link{display:inline-flex;min-height:44px;align-items:center;margin-bottom:4px;color:#3d6fbf;font-size:14px;font-weight:700;text-decoration:none}
.hero{padding:0 0 20px;border:0;border-bottom:1px solid #e7e9ed;border-radius:0;background:transparent;box-shadow:none}
.eyebrow{color:#3778e5;font-size:12px;font-weight:800;letter-spacing:.1em;text-transform:uppercase}
h1{margin:7px 0 6px;color:#17191d;font-size:clamp(28px,5vw,38px);line-height:1.14;letter-spacing:-.035em}
.hero p{max-width:680px;margin:0;color:#747b87;font-size:14px;line-height:1.65}
.pending-pill{display:inline-flex;margin-top:14px;padding:6px 11px;border:1px solid #d9e4f7;border-radius:999px;color:#3d6fbf;background:#f2f6fd;font-size:12px;font-weight:700}
.pending-notice{display:grid;gap:4px;margin:16px 0;padding:14px 16px;border:1px solid #dfe5ee;border-radius:10px;background:#f7f9fc;color:#343a43}
.pending-notice span{color:#747b87;font-size:13px;line-height:1.55}
.section-grid{display:grid;gap:10px}
.info-card{display:grid;grid-template-columns:8px minmax(0,1fr);gap:13px;padding:17px;border:1px solid #e7e9ed;border-radius:10px;background:#fff;box-shadow:0 1px 2px rgba(16,24,40,.025)}
.card-mark{width:5px;height:30px;margin-top:1px;border-radius:3px;background:#3778e5}
h2{margin:0 0 6px;color:#252a31;font-size:16px}
.info-card p,.rules-card li{margin:0;color:#747b87;font-size:14px;line-height:1.6}
.rules-card{margin-top:12px;padding:18px;border:1px solid #e7e9ed;border-radius:10px;background:#fff}
.rules-card ul{display:grid;gap:8px;margin:10px 0 0;padding-left:20px}
@media(min-width:900px){.student-target-page{padding-top:34px}.section-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:520px){.student-target-page{padding:18px 14px calc(96px + env(safe-area-inset-bottom))}.hero{padding-bottom:16px}h1{font-size:28px}.hero p{font-size:13px}.info-card,.rules-card{padding:15px}.section-grid{gap:9px}}
</style>
