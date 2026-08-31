<script setup lang="ts">
import type { AdminPageId } from '@/views/admin/adminPageCatalog'

defineProps<{ pageId: AdminPageId }>()
const blocked = '暂未开放：所需业务数据尚未就绪，不会提交或生成模拟结果。'
</script>

<template>
  <div class="target-workspace" :data-target-layout="pageId">
    <template v-if="pageId==='ADM01'">
      <section class="dashboard-toolbar"><div><strong>经营时间范围</strong><p>经营数据开放后将同时显示统计口径和更新时间。</p></div><select disabled aria-label="工作台时间范围"><option>本月</option></select></section>
      <div class="metric-grid" aria-label="经营指标空态"><article v-for="label in ['活跃学员','今日场次','待处理申请','本月课消']" :key="label"><span>{{label}}</span><i class="skeleton metric"/><small>暂无可计算数据</small></article></div>
      <div class="dashboard-columns"><section><h2>待处理事项</h2><div class="empty-illustration"><b>0</b><p>聚合待办暂未开放</p></div></section><section><h2>快捷入口</h2><div class="shortcut-grid"><button disabled>审核注册申请</button><button disabled>查看即将开课</button><button disabled>处理到期权益</button><button disabled>查看经营报表</button></div></section></div>
    </template>

    <template v-else-if="pageId==='ADM12'">
      <div class="identity-shell"><aside><div class="avatar-skeleton"/><i class="skeleton name"/><span>账号状态暂不可查看</span></aside><section><h2>账号身份</h2><dl><div><dt>姓名</dt><dd>—</dd></div><div><dt>手机号</dt><dd>—</dd></div><div><dt>唯一角色</dt><dd>—</dd></div><div><dt>账号状态</dt><dd>—</dd></div></dl><h3>租户与门店范围</h3><div class="scope-map"><span>公司范围</span><b>→</b><span>主门店</span><b>→</b><span>历史业务关系只读</span></div></section></div>
      <footer class="detail-footer"><span>{{blocked}}</span><router-link to="/admin/users">返回账号列表</router-link></footer>
    </template>

    <template v-else-if="pageId==='ADM14'">
      <form class="filter-bar"><label>申请状态<select disabled><option>全部状态</option><option>待审核</option><option>已通过</option><option>已拒绝</option></select></label><label>申请人<input disabled placeholder="姓名或手机号"></label><button disabled>查询申请</button></form>
      <section class="table-shell"><header><span>申请人</span><span>申请公司 / 主门店</span><span>申请时间</span><span>审核状态</span><span>操作</span></header><div class="table-empty"><div class="document-icon">申</div><strong>暂无注册申请数据</strong><p>{{blocked}}</p></div></section>
    </template>

    <template v-else-if="pageId==='ADM15'">
      <div class="review-grid"><section class="application-card"><h2>申请人资料</h2><dl><div><dt>姓名 / 手机号</dt><dd>—</dd></div><div><dt>目标公司</dt><dd>—</dd></div><div><dt>主门店</dt><dd>—</dd></div><div><dt>申请时间</dt><dd>—</dd></div></dl><h3>租户范围核对</h3><label><input type="checkbox" disabled>申请公司在当前权限范围</label><label><input type="checkbox" disabled>主门店属于申请公司</label></section><form class="review-form"><h2>初始权益与审核结论</h2><label>卡类型<select disabled><option>待申请详情返回</option></select></label><label>有效期<input type="text" disabled placeholder="开始日 — 到期日"></label><label>初始余额<input type="number" disabled></label><label>审核意见<textarea disabled placeholder="拒绝时原因必填"></textarea></label><div class="danger-actions"><button disabled>批准并创建账号</button><button disabled>拒绝申请</button></div><p>{{blocked}} 审核终态不可逆。</p></form></div>
    </template>

    <template v-else-if="pageId==='ADM16'">
      <form class="filter-bar"><label>教练<input disabled placeholder="姓名或手机号"></label><label>主门店<select disabled><option>全部门店</option></select></label><label>账号状态<select disabled><option>全部状态</option></select></label><button disabled>筛选教练</button></form>
      <section class="people-list"><header><span>教练</span><span>主门店</span><span>账号状态</span><span>数据范围</span><span>详情</span></header><div class="people-empty"><div class="avatar-stack"><i/><i/><i/></div><strong>暂无教练资源数据</strong><p>不从账号列表推断教练聚合信息。</p></div></section>
    </template>

    <template v-else-if="pageId==='ADM17'">
      <header class="trainer-profile"><div class="avatar-skeleton"/><div><i class="skeleton name"/><p>手机号、主门店与账号状态暂不可查看</p></div><span>只读</span></header>
      <nav class="detail-tabs"><button disabled>资料</button><button disabled>授课场次</button><button disabled>负责学员</button><button disabled>历史记录</button></nav>
      <div class="trainer-panels"><section><h2>身份与主门店</h2><dl><div><dt>唯一角色</dt><dd>训练师</dd></div><div><dt>主门店</dt><dd>—</dd></div><div><dt>跨门店授课</dt><dd>由真实场次决定</dd></div></dl></section><section><h2>近期授课</h2><div class="timeline-empty"><i/><i/><i/><p>暂无可展示的授课历史</p></div></section></div>
    </template>

    <template v-else-if="pageId==='ADM31'">
      <section class="attendance-head"><label>选择场次<select disabled><option>场次聚合入口暂未开放</option></select></label><div class="attendance-stats"><span>应到<strong>—</strong></span><span>出勤<strong>—</strong></span><span>迟到<strong>—</strong></span><span>缺席 / 请假<strong>—</strong></span></div></section>
      <div class="attendance-layout"><section class="attendance-roster"><header><span>学员</span><span>预约状态</span><span>签到状态</span><span>权益扣减</span></header><div class="table-empty"><strong>先选择可签到场次</strong><p>出勤或迟到才扣减；预约本身只预占。</p></div></section><aside class="batch-panel"><h2>批量签到</h2><label v-for="status in ['出勤','迟到','缺席','请假']" :key="status"><input type="radio" disabled>{{status}}</label><button disabled>整批提交</button><h3>状态更正</h3><textarea disabled placeholder="不同状态更正原因必填"/><p>任一失败整批回滚，不显示部分成功。</p></aside></div>
    </template>

    <template v-else-if="pageId==='ADM32'">
      <form class="filter-bar"><label>学员<input disabled placeholder="姓名或手机号"></label><label>规划状态<select disabled><option>进行中</option><option>已完成</option><option>已暂停</option></select></label><button disabled>查找规划</button></form>
      <section class="plan-overview"><header><div><span>训练规划</span><h2>请选择学员查看</h2></div><b>管理角色只读</b></header><p>同一学员最多一份进行中的规划；更换主要训练师前必须先处理现有规划。</p><div class="progress-track"><i/></div><div class="plan-phases"><article v-for="phase in ['目标与基线','阶段安排','进度记录','完成结论']" :key="phase"><span>{{phase}}</span><p>等待真实规划数据</p></article></div></section>
    </template>

    <template v-else-if="pageId==='ADM33'">
      <form class="records-filter"><label>学员<input disabled placeholder="搜索学员"></label><label>课程<input disabled placeholder="课程名称"></label><label>档案状态<select disabled><option>全部状态</option></select></label><label>上课日期<input type="date" disabled></label><button disabled>筛选课时档案</button></form>
      <section class="records-table"><header><span>上课时间</span><span>学员</span><span>课程 / 场次</span><span>训练师</span><span>档案状态</span><span>反馈</span></header><div class="table-empty"><strong>暂无课时档案</strong><p>团体课按实际参与学员分别形成独立档案。</p></div></section>
    </template>

    <template v-else-if="pageId==='ADM34'">
      <header class="record-title"><div><small>课时档案编号 —</small><h2>课程与学员快照</h2><p>上课时间 · 训练师 · 门店 / 教室</p></div><span>只读</span></header>
      <div class="record-detail"><section><h3>本节目标与训练内容</h3><div class="content-empty"><i/><i/><i/><p>等待真实档案内容</p></div><h3>训练师备注</h3><textarea disabled placeholder="管理角色不能代训练师编辑"></textarea></section><aside><h3>私有媒体</h3><div class="media-grid"><i v-for="n in 4" :key="n">图片</i></div><h3>学员反馈</h3><p class="soft-empty">暂无关联反馈</p></aside></div>
    </template>

    <template v-else-if="pageId==='ADM35'">
      <div class="template-toolbar"><label>搜索模板<input disabled placeholder="模板名称"></label><label>状态<select disabled><option>全部状态</option></select></label><button disabled>新建公司共享模板</button></div>
      <section class="template-library"><aside><strong>模板分类</strong><button disabled>全部</button><button disabled>训练目标</button><button disabled>动作组合</button><button disabled>注意事项</button></aside><div class="template-empty"><div class="template-sheet"><i/><i/><i/></div><strong>暂无共享课时模板</strong><p>门店经理只读；平台或公司管理员按公司范围管理。</p></div></section>
    </template>

    <template v-else-if="pageId==='ADM36'">
      <form class="template-editor"><section><h2>模板基础信息</h2><label>模板名称<input disabled></label><label>目标公司<select disabled><option>按权限范围选择</option></select></label><label>生命周期<select disabled><option>启用</option><option>停用</option></select></label><label>适用课程类型<select disabled><option>请选择</option></select></label></section><section><h2>课时内容模块</h2><div v-for="label in ['训练目标','热身安排','核心练习','放松与注意事项']" :key="label" class="builder-row"><span>{{label}}</span><textarea disabled placeholder="编辑功能暂未开放"></textarea><button disabled>调整顺序</button></div></section><footer><button disabled>保存模板</button><button disabled>启用或停用</button><p>加载到课时档案后形成独立内容，后续模板修改不会影响已有档案。</p></footer></form>
    </template>

    <template v-else-if="pageId==='ADM37'">
      <form class="feedback-filter"><label>学员 / 训练师<input disabled placeholder="按范围搜索"></label><label>课程日期<input type="date" disabled></label><label>是否含图片<select disabled><option>全部</option><option>含图片</option></select></label><button disabled>筛选反馈</button></form>
      <section class="feedback-inbox"><header><span>学员</span><span>关联课时档案</span><span>训练师</span><span>提交时间</span><span>私有图片</span></header><div class="mail-empty"><div>✉</div><strong>反馈收件箱为空</strong><p>管理角色只读，不能代学员填写反馈。</p></div></section>
    </template>

    <template v-else-if="pageId==='ADM38'">
      <div class="feedback-detail"><header><div><small>学员反馈 · 只读</small><h2>关联课时档案</h2><p>学员 · 课程 · 训练师 · 完成时间</p></div><span>提交状态待返回</span></header><section><h3>反馈文字</h3><div class="quote-empty">等待真实反馈内容</div></section><section><h3>私有图片</h3><div class="media-grid"><i v-for="n in 3" :key="n">图片</i></div></section><footer>每份已完成课时档案最多一份反馈；学员可修改但不可删除。</footer></div>
    </template>

    <template v-else-if="pageId==='ADM39'">
      <form class="report-filter"><label>报告状态<select disabled><option>全部</option><option>草稿</option><option>已发布</option></select></label><label>学员<input disabled placeholder="姓名或手机号"></label><label>训练师<input disabled placeholder="训练师"></label><label>报告周期<input type="month" disabled></label><button disabled>筛选阶段报告</button></form>
      <section class="report-list"><header><span>报告周期</span><span>学员</span><span>训练师</span><span>版本状态</span><span>发布时间</span></header><div class="table-empty"><div class="report-icon">R</div><strong>暂无阶段报告</strong><p>管理角色只能查看，不能代训练师生成或发布。</p></div></section>
    </template>

    <template v-else-if="pageId==='ADM40'">
      <header class="report-cover"><div><small>阶段报告 · 冻结快照</small><h2>学员与报告周期</h2><p>训练师 · 创建时间 · 发布时间</p></div><span>版本 —</span></header>
      <div class="report-detail"><aside><nav><span>训练概览</span><span>体测变化</span><span>课时与反馈</span><span>结论建议</span><span>版本历史</span></nav></aside><article><section><h3>训练概览</h3><div class="chart-empty"><i/><i/><i/><i/><p>只展示报告生成时冻结的数据</p></div></section><section class="report-split"><div><h3>体测摘要</h3><p>无快照数据</p></div><div><h3>课时与反馈摘要</h3><p>无快照数据</p></div></section><section><h3>发布与版本历史</h3><div class="version-line"><i/><span>等待真实版本记录</span></div><p>已发布报告不可撤回或覆盖；修正通过新版本报告表达。</p></section></article></div>
    </template>
  </div>
</template>

<style scoped>
.target-workspace{display:grid;gap:18px;min-width:0}.target-workspace section,.target-workspace form,.target-workspace article,.target-workspace aside,.target-workspace header{min-width:0}.target-workspace h2,.target-workspace h3{margin:0}.target-workspace p{color:#737b89}.target-workspace input,.target-workspace select,.target-workspace textarea,.target-workspace button{min-height:40px;border:1px solid #dfe4eb;border-radius:9px;padding:8px 11px;background:#f7f8fa;color:#7b8290}.target-workspace textarea{min-height:82px;resize:none}.target-workspace label{display:grid;gap:6px;color:#596171;font-size:13px}.skeleton{display:block;border-radius:7px;background:linear-gradient(90deg,#eef1f5,#f8f9fb,#eef1f5)}.metric-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px}.metric-grid article{display:grid;gap:12px;padding:18px;border:1px solid #e9edf3;border-radius:16px;background:#fff}.metric-grid .metric{width:55%;height:28px}.dashboard-toolbar,.attendance-head,.record-title,.trainer-profile,.report-cover,.feedback-detail>header,.plan-overview>header{display:flex;align-items:center;justify-content:space-between;gap:18px;padding:18px;border:1px solid #e7ecf3;border-radius:16px;background:#fff}.dashboard-columns,.trainer-panels,.record-detail,.review-grid{display:grid;grid-template-columns:1fr 1fr;gap:16px}.dashboard-columns>section,.trainer-panels>section,.record-detail>section,.record-detail>aside,.application-card,.review-form{padding:20px;border:1px solid #e8edf4;border-radius:16px;background:#fff}.empty-illustration,.table-empty,.people-empty,.mail-empty,.template-empty{display:grid;place-items:center;min-height:190px;text-align:center}.empty-illustration b{font-size:46px;color:#b5bdc9}.shortcut-grid{display:grid;grid-template-columns:1fr 1fr;gap:10px}.identity-shell{display:grid;grid-template-columns:240px 1fr;overflow:hidden;border:1px solid #e6ebf2;border-radius:18px;background:#fff}.identity-shell aside{display:grid;place-items:center;align-content:center;gap:12px;padding:28px;background:#f7f9fc}.identity-shell>section{padding:24px}.avatar-skeleton{width:72px;height:72px;border-radius:50%;background:#e8edf4}.skeleton.name{width:120px;height:18px}.target-workspace dl{display:grid;grid-template-columns:1fr 1fr;gap:12px}.target-workspace dl div{padding:12px;border-radius:10px;background:#f7f9fc}.target-workspace dt{font-size:12px;color:#7a8290}.target-workspace dd{margin:6px 0 0}.scope-map,.detail-footer,.detail-tabs,.danger-actions,.template-toolbar{display:flex;align-items:center;flex-wrap:wrap;gap:10px}.scope-map span{padding:10px;border-radius:9px;background:#edf4ff}.detail-footer{justify-content:space-between;padding:14px 18px;border-radius:12px;background:#fff7f4}.filter-bar,.records-filter,.feedback-filter,.report-filter,.template-toolbar{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;padding:16px;border:1px solid #e8edf4;border-radius:15px;background:#fff}.table-shell,.people-list,.records-table,.feedback-inbox,.report-list{overflow:hidden;border:1px solid #e5eaf1;border-radius:16px;background:#fff}.table-shell>header,.people-list>header,.records-table>header,.feedback-inbox>header,.report-list>header,.attendance-roster>header{display:grid;gap:12px;padding:13px 16px;background:#f5f7fa;color:#596171;font-size:12px;font-weight:700}.table-shell>header,.people-list>header{grid-template-columns:1fr 1.2fr .8fr .7fr .5fr}.records-table>header{grid-template-columns:.8fr 1fr 1.2fr 1fr .7fr .6fr}.feedback-inbox>header,.report-list>header{grid-template-columns:repeat(5,1fr)}.document-icon,.report-icon,.mail-empty>div{display:grid;place-items:center;width:52px;height:52px;border-radius:16px;background:#edf4ff;color:#4775bd;font-size:22px}.review-form,.application-card{display:grid;gap:13px}.trainer-profile{justify-content:flex-start}.trainer-profile>span,.record-title>span,.report-cover>span{margin-left:auto;padding:6px 10px;border-radius:999px;background:#f1f3f6}.detail-tabs button:first-child{border-color:#bcd1f5;background:#edf4ff}.timeline-empty{display:grid;grid-template-columns:16px 1fr;gap:8px}.timeline-empty i{grid-column:1;width:10px;height:10px;border-radius:50%;background:#d6dee9}.attendance-stats{display:flex;flex-wrap:wrap;gap:18px}.attendance-stats span{display:grid}.attendance-layout{display:grid;grid-template-columns:1fr 260px;gap:16px}.attendance-roster,.batch-panel,.plan-overview,.template-library,.template-editor,.feedback-detail,.report-detail{border:1px solid #e6ebf2;border-radius:17px;background:#fff}.attendance-roster>header{grid-template-columns:1.2fr 1fr 1fr 1fr}.batch-panel{display:grid;gap:10px;padding:18px}.plan-overview{padding:22px}.progress-track{height:10px;margin:22px 0;border-radius:99px;background:#edf0f4}.progress-track i{display:block;width:0;height:100%}.plan-phases{display:grid;grid-template-columns:repeat(4,1fr);gap:10px}.plan-phases article{padding:14px;border-left:3px solid #d7e3f7;background:#f8faff}.content-empty{display:grid;gap:8px;margin:14px 0}.content-empty i{height:12px;border-radius:6px;background:#edf0f4}.media-grid{display:grid;grid-template-columns:repeat(2,1fr);gap:8px}.media-grid i{display:grid;place-items:center;aspect-ratio:1;border-radius:10px;background:#f0f2f5;color:#9aa1ad;font-style:normal}.soft-empty,.quote-empty{padding:24px;border-radius:12px;background:#f7f8fa;text-align:center}.template-library{display:grid;grid-template-columns:200px 1fr;min-height:300px}.template-library aside{display:grid;align-content:start;gap:8px;padding:18px;border-right:1px solid #e8edf3}.template-sheet{width:90px;padding:14px;border:1px solid #dce2ea;border-radius:8px}.template-sheet i{display:block;height:8px;margin:7px 0;background:#e7ebf1}.template-editor{display:grid;gap:20px;padding:22px}.template-editor>section{display:grid;grid-template-columns:1fr 1fr;gap:13px}.template-editor h2{grid-column:1/-1}.builder-row{display:grid;grid-template-columns:130px 1fr 110px;grid-column:1/-1;gap:10px}.feedback-detail{display:grid;gap:16px;padding:20px}.report-detail{display:grid;grid-template-columns:190px 1fr;overflow:hidden}.report-detail aside{padding:18px;background:#f7f9fc}.report-detail nav{display:grid;gap:8px}.report-detail nav span{padding:9px}.report-detail article{display:grid;gap:18px;padding:22px}.chart-empty{display:flex;align-items:end;gap:12px;height:150px;padding:18px;background:#f7f9fc}.chart-empty i{width:30px;height:30%;background:#dce7f8}.chart-empty i:nth-child(2){height:55%}.chart-empty i:nth-child(3){height:42%}.chart-empty i:nth-child(4){height:70%}.chart-empty p{align-self:center}.report-split{display:grid;grid-template-columns:1fr 1fr;gap:12px}.report-split>div{padding:16px;border:1px solid #edf0f4;border-radius:12px}.version-line{display:flex;gap:10px;align-items:center}.version-line i{width:10px;height:10px;border-radius:50%;background:#7ea4dd}
@media(max-width:850px){.metric-grid,.plan-phases{grid-template-columns:repeat(2,1fr)}.dashboard-columns,.trainer-panels,.review-grid,.record-detail,.attendance-layout,.report-detail{grid-template-columns:1fr}.filter-bar,.records-filter,.feedback-filter,.report-filter,.template-toolbar{grid-template-columns:repeat(2,1fr)}.template-library{grid-template-columns:1fr}.template-library aside{grid-template-columns:repeat(4,1fr);border-right:0;border-bottom:1px solid #e8edf3}.table-shell>header,.people-list>header,.records-table>header,.feedback-inbox>header,.report-list>header{grid-template-columns:repeat(2,1fr)}}
@media(max-width:560px){.metric-grid,.plan-phases,.shortcut-grid,.filter-bar,.records-filter,.feedback-filter,.report-filter,.template-toolbar,.target-workspace dl,.template-editor>section,.report-split{grid-template-columns:1fr}.identity-shell{grid-template-columns:1fr}.builder-row{grid-template-columns:1fr}.template-library aside{grid-template-columns:1fr 1fr}.dashboard-toolbar,.attendance-head,.trainer-profile,.record-title,.report-cover,.feedback-detail>header{align-items:flex-start;flex-direction:column}.trainer-profile>span,.record-title>span,.report-cover>span{margin-left:0}.attendance-stats{display:grid;grid-template-columns:1fr 1fr}}
</style>
