<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { showConfirmDialog, showToast } from 'vant'

import { companiesApi, type Company } from '@/api/modules/companies'
import { courseTemplatesApi, type CourseTemplate, type CourseTemplateWrite } from '@/api/modules/courses'
import EmptyState from '@/components/common/EmptyState.vue'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'
import PrivateImageUploader from '@/components/common/PrivateImageUploader.vue'
import PrivateMediaImage from '@/components/common/PrivateMediaImage.vue'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const loading = ref(true), saving = ref(false), mediaBusy = ref(false), showEditor = ref(false)
const items = ref<CourseTemplate[]>([]), companies = ref<Company[]>([])
const q = ref(''), category = ref(''), status = ref(''), editing = ref<string>()
const canWrite = computed(() => ['super_admin', 'company_admin'].includes(auth.user?.role ?? ''))
const isSuperAdmin = computed(() => auth.user?.role === 'super_admin')
const form = reactive<CourseTemplateWrite>({
  name: '', category: 'group', default_duration_minutes: 60,
  default_capacity: 10, difficulty: 'beginner', description: '', cover: '',
  count_cost: 1, stored_value_cost: 1, status: 'active', company_id: undefined,
})
const coverReferences = computed({
  get: () => form.cover ? [form.cover] : [],
  set: (references: string[]) => { form.cover = references[0] ?? '' },
})

async function load() {
  loading.value = true
  try {
    const [templates, companyItems] = await Promise.all([
      courseTemplatesApi.getList(Object.fromEntries(Object.entries({ q: q.value, category: category.value, status: status.value }).filter(([, value]) => value))),
      isSuperAdmin.value ? companiesApi.getList() : Promise.resolve([]),
    ])
    items.value = templates
    companies.value = companyItems
  } finally { loading.value = false }
}

function edit(item: CourseTemplate) {
  editing.value = item.id
  Object.assign(form, {
    company_id: Number(item.company_id), name: item.name, category: item.category,
    default_duration_minutes: item.default_duration_minutes,
    default_capacity: item.default_capacity, difficulty: item.difficulty,
    description: item.description, cover: item.cover, count_cost: item.count_cost,
    stored_value_cost: item.stored_value_cost, status: item.status,
  })
  showEditor.value = true
}

function reset() {
  showEditor.value = false
  editing.value = undefined
  Object.assign(form, {
    company_id: undefined, name: '', category: 'group', default_duration_minutes: 60,
    default_capacity: 10, difficulty: 'beginner', description: '', cover: '',
    count_cost: 1, stored_value_cost: 1, status: 'active',
  })
}

function startCreate() { reset(); showEditor.value = true }
function categoryLabel(value: CourseTemplate['category']) {
  return { private: '🔵 私教', small_group: '🟠 小班', group: '🟢 团课' }[value]
}

async function save() {
  if (!canWrite.value || saving.value || mediaBusy.value) return
  if (isSuperAdmin.value && !form.company_id) { showToast('超级管理员必须先选择目标公司'); return }
  if (form.category === 'private') form.default_capacity = 1
  saving.value = true
  try {
    if (editing.value) {
      const { company_id, ...changes } = form
      await courseTemplatesApi.update(editing.value, changes)
    } else await courseTemplatesApi.create(form)
    showToast('课程模板已保存'); reset(); await load()
  } catch { showToast('保存失败，请检查权限、名称、费用或媒体状态') }
  finally { saving.value = false }
}

async function remove(id: string) {
  await showConfirmDialog({ title: '确认删除课程模板' })
  try { await courseTemplatesApi.delete(id); await load() }
  catch { showToast('已被排课引用，请改为停用') }
}
onMounted(load)
</script>

<template>
  <section class="page">
    <header class="page-head"><div><h1>课程模板</h1><p>模板只定义默认值，不代表已发布场次</p></div><van-button v-if="canWrite" type="primary" @click="startCreate">新建课程模板</van-button></header>
    <form class="toolbar" @submit.prevent="load">
      <input v-model="q" placeholder="搜索名称">
      <select v-model="category"><option value="">全部类型</option><option value="private">私教</option><option value="small_group">小班</option><option value="group">团课</option></select>
      <select v-model="status"><option value="">全部状态</option><option value="active">启用</option><option value="disabled">停用</option></select>
      <button>查询</button>
    </form>
    <van-dialog v-model:show="showEditor" :title="editing ? '编辑课程模板' : '新建课程模板'" :show-confirm-button="false" close-on-click-overlay>
    <form v-if="canWrite" class="edit-form course-dialog-form" @submit.prevent="save">
      <h2>{{ editing ? '编辑' : '新增' }}模板</h2>
      <select v-if="isSuperAdmin" v-model.number="form.company_id" :disabled="Boolean(editing)" required>
        <option :value="undefined">选择目标公司</option><option v-for="company in companies" :key="company.id" :value="Number(company.id)">{{ company.name }}</option>
      </select>
      <input v-model="form.name" required placeholder="课程名">
      <select v-model="form.category"><option value="private">私教</option><option value="small_group">小班</option><option value="group">团课</option></select>
      <input v-model.number="form.default_duration_minutes" type="number" min="1" required placeholder="时长">
      <input v-model.number="form.default_capacity" type="number" min="1" :disabled="form.category === 'private'" required placeholder="容量">
      <select v-model="form.difficulty"><option value="beginner">初级</option><option value="intermediate">中级</option><option value="advanced">高级</option></select>
      <label>私有封面</label>
      <PrivateImageUploader v-model="coverReferences" purpose="course_template_cover" :max-count="1" :company-id="form.company_id" :disabled="isSuperAdmin && !form.company_id" @busy="mediaBusy = $event" />
      <input v-model.number="form.count_cost" type="number" min="1" required placeholder="次卡扣次">
      <input v-model.number="form.stored_value_cost" type="number" min="1" required placeholder="储值扣费（分）">
      <select v-model="form.status"><option value="active">启用</option><option value="disabled">停用</option></select>
      <textarea v-model="form.description" placeholder="课程说明" />
      <button :disabled="saving || mediaBusy">{{ mediaBusy ? '封面上传中…' : saving ? '保存中…' : editing ? '保存修改' : '创建' }}</button>
      <button type="button" class="secondary" @click="reset">取消</button>
    </form>
    </van-dialog>
    <p v-if="!canWrite" class="hint">当前角色仅可查看课程模板，不能新增、修改或删除。</p>
    <LoadingSpinner :show="loading" /><EmptyState v-if="!loading && !items.length" title="暂无课程模板" />
    <div class="data-grid">
      <van-card v-for="item in items" :key="item.id" :title="item.name" :desc="`${item.default_duration_minutes} 分钟 · ${item.default_capacity} 人`" :price="`次卡 ${item.count_cost} / 储值 ${item.stored_value_cost}`" class="course-card">
        <template #thumb><PrivateMediaImage v-if="item.cover" class="course-cover" :reference="item.cover" :alt="`${item.name}封面`" /><div v-else class="course-cover empty-cover">暂无封面</div></template>
        <template #tags><van-tag plain type="primary">{{ categoryLabel(item.category) }}</van-tag> <span class="status" :class="item.status">{{ item.status === 'active' ? '启用' : '停用' }}</span></template>
        <template #footer><van-button v-if="canWrite" size="small" @click="edit(item)">编辑</van-button> <van-button v-if="canWrite && item.status === 'disabled'" size="small" type="danger" @click="remove(item.id)">删除</van-button></template>
      </van-card>
    </div>
  </section>
</template>

<style scoped>
.course-cover { width: 88px; height: 88px; overflow: hidden; border-radius: 10px; }
.empty-cover { display: grid; place-items: center; background: #eef2ee; color: #708077; font-size: 12px; }
.course-dialog-form { max-height: 75vh; overflow-y: auto; margin: 0; border: 0; box-shadow: none; }
</style>
