<script setup lang="ts">
withDefaults(defineProps<{ pageId:string; title:string; kicker:string; description:string; backTo?:string; available?:boolean }>(), { backTo:'', available:false })
</script>

<template>
  <main class="role-page student-page" :data-page-id="pageId">
    <router-link v-if="backTo" class="back" :to="backTo">← 返回</router-link>
    <header class="page-title"><div><span>{{ kicker }}</span><h1>{{ title }}</h1><p>{{ description }}</p></div><b v-if="!available">暂未开放</b></header>
    <aside v-if="!available" class="truthful-state" role="status"><i></i><div><strong>功能开发中</strong><p>页面内容暂不可操作，也不会生成预约、签到或训练记录。</p></div></aside>
    <slot />
  </main>
</template>

<style scoped>
.role-page{
  --student-blue:#3778e5;
  --student-ink:#17191d;
  --student-muted:#747b87;
  --student-line:#e7e9ed;
  --student-soft:#f6f7f9;
  width:min(100%,1040px);margin:auto;padding:28px 20px calc(104px + env(safe-area-inset-bottom));
  overflow-x:hidden;color:var(--student-ink);font-family:Inter,"SF Pro Display","PingFang SC","Microsoft YaHei",sans-serif;
}
.back{display:inline-flex;align-items:center;min-height:44px;margin-bottom:4px;color:#3d6fbf;font-size:14px;font-weight:700;text-decoration:none}
.page-title{display:flex;justify-content:space-between;gap:20px;align-items:flex-start;margin-bottom:22px;padding-bottom:20px;border-bottom:1px solid var(--student-line)}
.page-title span{color:var(--student-blue);font-size:12px;font-weight:800;letter-spacing:.1em;text-transform:uppercase}
.page-title h1{margin:7px 0 6px;font-size:clamp(28px,5vw,38px);line-height:1.14;letter-spacing:-.035em}
.page-title p{max-width:680px;margin:0;color:var(--student-muted);font-size:14px;line-height:1.65}
.page-title b{flex:none;padding:7px 12px;border:1px solid #d9e4f7;border-radius:999px;color:#3d6fbf;background:#f2f6fd;font-size:12px}
.truthful-state{display:flex;gap:12px;margin:0 0 16px;padding:14px 16px;border:1px solid #dfe5ee;border-radius:12px;background:#f7f9fc}
.truthful-state i{width:8px;height:8px;margin-top:5px;border-radius:50%;background:var(--student-blue);box-shadow:0 0 0 4px #e4edfc}
.truthful-state p{margin:3px 0 0;color:var(--student-muted);font-size:13px}
.role-page :deep(a){color:#315fa8;text-decoration:none}
.role-page :deep(.panel){padding:20px;border:1px solid var(--student-line);border-radius:12px;background:#fff!important;box-shadow:0 1px 2px rgba(16,24,40,.025)}
.role-page :deep(.panel h2){margin:0 0 14px;font-size:17px;line-height:1.35;letter-spacing:-.01em}
.role-page :deep(.stack){display:grid;gap:12px}
.role-page :deep(.split){display:grid;grid-template-columns:minmax(0,1.35fr) minmax(260px,.65fr);gap:14px}
.role-page :deep(.metric-grid){display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px}
.role-page :deep(.metric){min-width:0;padding:16px;border:1px solid var(--student-line);border-radius:10px;background:#fff!important;color:#555d69;font-size:13px}
.role-page :deep(.metric strong){display:block;margin-top:10px;color:var(--student-blue);font-size:25px;line-height:1.15;overflow-wrap:anywhere}
.role-page :deep(.toolbar){display:flex;flex-wrap:wrap;gap:10px;align-items:end}
.role-page :deep(button),.role-page :deep(input),.role-page :deep(select),.role-page :deep(textarea){min-height:44px;border:1px solid #d8dce3;border-radius:8px;padding:0 12px;background:#fff;color:#353a43;font:inherit}
.role-page :deep(input:focus),.role-page :deep(select:focus),.role-page :deep(textarea:focus),.role-page :deep(button:focus-visible),.role-page :deep(a:focus-visible){outline:3px solid rgba(55,120,229,.2);outline-offset:2px;border-color:var(--student-blue)}
.role-page :deep(textarea){min-height:104px;padding:11px 12px;resize:vertical}
.role-page :deep(button){border-color:#15171a;background:#15171a;color:#fff;font-weight:700;cursor:pointer;transition:background .16s ease,transform .16s ease}
.role-page :deep(button:active:not(:disabled)){transform:translateY(1px)}
.role-page :deep(button:disabled){cursor:not-allowed;border-color:#e2e4e8;color:#9da3ae;background:#eff1f4}
.role-page :deep(.empty){display:grid;place-items:center;min-height:150px;padding:26px 20px;text-align:center;color:var(--student-muted);border:1px dashed #d6dae1;border-radius:10px;background:#fafafa}
.role-page :deep(.empty i){display:block;width:42px;height:42px;margin:auto auto 12px;border:1px solid #d9e4f7;border-radius:50%;background:#f1f5fc}
.role-page :deep(.empty p){margin:6px 0 0;line-height:1.55}
.role-page :deep(.list){display:grid;gap:8px}
.role-page :deep(.row){display:flex;justify-content:space-between;gap:14px;align-items:center;min-width:0;padding:14px;border:1px solid #eceef1;border-radius:8px;background:#fafafa}
.role-page :deep(.row b){text-align:right;overflow-wrap:anywhere}
.role-page :deep(.row small){display:block;margin-top:4px;color:#7f8792;line-height:1.45}
.role-page :deep(.tabs){display:flex;gap:4px;padding:4px;border:1px solid #e2e5e9;border-radius:10px;background:#f3f4f6}
.role-page :deep(.tabs button){flex:1;min-width:0;border:0;border-radius:7px;color:#69717d;background:transparent;box-shadow:none;font-weight:700}
.role-page :deep(.tabs button.active){color:#17191d;background:#fff;box-shadow:0 1px 3px rgba(16,24,40,.08)}
.role-page :deep(.timeline-item){position:relative;padding:0 0 20px 26px;border-left:2px solid #dfe6f2}
.role-page :deep(.timeline-item::before){position:absolute;left:-7px;top:0;width:12px;height:12px;border:2px solid #fff;border-radius:50%;background:var(--student-blue);box-shadow:0 0 0 1px #cddbf1;content:''}
.role-page :deep(.chart){display:flex;align-items:flex-end;gap:10px;height:160px;padding:16px;border:1px solid #e5e9ef;border-radius:10px;background:#fafbfc!important}
.role-page :deep(.bar){flex:1;min-height:12px;border-radius:4px 4px 2px 2px;background:#8eb5f2}
.role-page :deep(.course-card){display:grid;grid-template-columns:76px minmax(0,1fr) auto;gap:14px;align-items:center;padding:14px;border:1px solid var(--student-line);border-radius:12px;background:#fff;color:var(--student-ink)}
.role-page :deep(.course-card .thumb){width:76px;height:76px;aspect-ratio:1;overflow:hidden;border:1px solid #e1e6ee;border-radius:10px;background:#f0f3f7!important;object-fit:cover}
.role-page :deep(.course-card strong){display:block;line-height:1.4}
.role-page :deep(.course-card small){display:block;margin-top:4px;color:#77808c;line-height:1.45}
.role-page :deep(.status-chip){display:inline-flex;align-items:center;justify-content:center;width:max-content;max-width:100%;padding:5px 10px;border:1px solid #d8e3f5;border-radius:999px;color:#315fa8;background:#f1f5fc;font-size:12px;line-height:1.35;white-space:normal;text-align:center}
.role-page :deep(.pending-note){padding:11px 13px;border:1px solid #e1e6ee;border-radius:8px;color:#5e6876;background:#f7f9fc;font-size:13px;line-height:1.55}
.role-page :deep(.pending-note[role="alert"]){border-color:#f1d0d0;color:#9d3939;background:#fff7f7}
.role-page :deep(.form-grid){display:grid;grid-template-columns:1fr 1fr;gap:14px}
.role-page :deep(label){display:grid;gap:7px;color:#555e6f;font-size:13px;font-weight:600}
.role-page :deep(.full){grid-column:1/-1}
.role-page :deep(.toolbar>a){display:inline-flex;align-items:center;justify-content:center;min-height:40px;padding:0 13px;border:1px solid #d8dce3;border-radius:8px;color:#252a31;background:#fff;font-weight:700}
@media(max-width:680px){
  .role-page{padding:18px 14px calc(96px + env(safe-area-inset-bottom))}
  .back{margin-bottom:2px;font-size:13px}
  .page-title{display:grid;gap:11px;margin-bottom:16px;padding-bottom:16px}
  .page-title b{justify-self:start}.page-title h1{margin:5px 0;font-size:28px}.page-title p{font-size:13px;line-height:1.55}
  .role-page :deep(.panel){padding:16px;border-radius:10px}
  .role-page :deep(.metric-grid){grid-template-columns:repeat(2,minmax(0,1fr))}
  .role-page :deep(.split),.role-page :deep(.form-grid){grid-template-columns:1fr}
  .role-page :deep(.full){grid-column:auto}
  .role-page :deep(.row){align-items:flex-start;flex-direction:column;gap:8px}
  .role-page :deep(.row b){text-align:left}
  .role-page :deep(.toolbar){display:grid;grid-template-columns:1fr 1fr;width:100%}
  .role-page :deep(.toolbar label),.role-page :deep(.toolbar>button),.role-page :deep(.toolbar>a){width:100%;min-width:0}
  .role-page :deep(.toolbar label:first-child:last-child){grid-column:1/-1}
  .role-page :deep(.course-card){grid-template-columns:64px minmax(0,1fr);gap:12px;padding:12px}
  .role-page :deep(.course-card .thumb){width:64px;height:64px}
  .role-page :deep(.course-card>button),.role-page :deep(.course-card>.status-chip),.role-page :deep(.course-card>.stack){grid-column:1/-1;width:100%}
  .role-page :deep(.course-card>.stack button),.role-page :deep(.course-card>.stack a){width:100%}
  .role-page :deep(.tabs){overflow-x:auto;scrollbar-width:none}.role-page :deep(.tabs button){min-width:92px}
}
@media(max-width:390px){
  .role-page{padding-inline:12px}
  .role-page :deep(.metric-grid){grid-template-columns:1fr 1fr}
  .role-page :deep(.metric){padding:13px}.role-page :deep(.metric strong){font-size:21px}
  .role-page :deep(.toolbar){grid-template-columns:1fr}
}
</style>
