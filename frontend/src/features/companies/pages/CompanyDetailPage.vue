<script setup lang="ts">
import { onMounted, ref } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import {
  deleteCompany,
  fetchCompany,
  updateCompany,
  setCompanyActive,
} from '@/features/companies/api';
import {
  canDeleteCompany,
  canEditCompany,
  type Company,
  type CompanyWriteInput,
} from '@/features/companies/model';
import { CompanyForm } from '@/features/companies/components';
import { AppPage, AppLoading, AppError, confirmAction } from '@/app/components';
import { collectPaginatedItems, getErrorMessage } from '@/shared/api';
import { fetchStores, StoreList, type Store } from '@/features/stores';
import { useAuthStore } from '@/features/auth';

const route = useRoute();
const router = useRouter();
const auth = useAuthStore();
const allowCompanyEdit = canEditCompany(auth.userRole);
const allowCompanyDelete = canDeleteCompany(auth.userRole);
const company = ref<Company | null>(null);
const loading = ref(true);
const error = ref('');
const actionError = ref('');
const actionBusy = ref(false);
const stores = ref<Store[]>([]);

onMounted(async () => {
  try {
    const id = Number(route.params.id);
    const [detail, companyStores] = await Promise.all([
      fetchCompany(id),
      collectPaginatedItems((page, pageSize) => fetchStores({ companyId: id, page, pageSize })),
    ]);
    company.value = detail;
    stores.value = companyStores;
  } catch {
    error.value = '公司不存在';
  } finally {
    loading.value = false;
  }
});

async function handleUpdate(data: CompanyWriteInput) {
  company.value = await updateCompany(Number(route.params.id), data);
}
async function toggleStatus() {
  if (!company.value || actionBusy.value) return;
  const enabling = company.value.status !== 'active';
  if (
    !(await confirmAction({
      title: enabling ? '启用公司' : '停用公司',
      message: enabling
        ? '启用后公司及其业务资源将恢复使用。'
        : '停用公司可能影响其全部门店、用户、排课和预约。',
      confirmText: enabling ? '确认启用' : '确认停用',
      danger: !enabling,
    }))
  )
    return;
  actionBusy.value = true;
  actionError.value = '';
  try {
    company.value = await setCompanyActive(company.value.id, company.value.status !== 'active');
  } catch (cause) {
    actionError.value = getErrorMessage(cause, '公司状态更新失败，请稍后重试');
  } finally {
    actionBusy.value = false;
  }
}
async function removeCompany() {
  if (
    !company.value ||
    actionBusy.value ||
    !(await confirmAction({
      title: '删除公司',
      message: '删除后公司将无法恢复，并可能影响所属门店及历史业务数据。',
      confirmText: '确认删除',
      danger: true,
    }))
  )
    return;
  actionBusy.value = true;
  actionError.value = '';
  try {
    await deleteCompany(company.value.id);
    await router.push('/admin/companies');
  } catch (cause) {
    actionError.value = getErrorMessage(cause, '公司删除失败，请检查关联业务数据');
  } finally {
    actionBusy.value = false;
  }
}
</script>

<template>
  <AppPage :title="company?.name || '公司详情'">
    <AppLoading v-if="loading" />
    <AppError v-else-if="error" :message="error" />
    <template v-else-if="company"
      ><CompanyForm v-if="allowCompanyEdit" :initial="company" :on-submit="handleUpdate" />
      <p v-if="actionError" class="danger" role="alert">{{ actionError }}</p>
      <dl v-else>
        <dt>地址</dt>
        <dd>{{ company.contractStart }} 至 {{ company.contractEnd }}</dd>
        <dt>联系人</dt>
        <dd>{{ company.contactPerson }} {{ company.contactPhone }}</dd>
      </dl>
      <button v-if="allowCompanyEdit" type="button" :disabled="actionBusy" @click="toggleStatus">
        {{ company.status === 'active' ? '停用公司' : '启用公司' }}
      </button>
      <button
        v-if="allowCompanyDelete"
        class="danger"
        type="button"
        :disabled="actionBusy"
        @click="removeCompany"
      >
        {{ actionBusy ? '处理中…' : '删除公司' }}
      </button>
      <h2>所属门店</h2>
      <StoreList :stores="stores" @select="(store) => router.push(`/admin/stores/${store.id}`)"
    /></template>
  </AppPage>
</template>
