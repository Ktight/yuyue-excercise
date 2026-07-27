<script setup lang="ts">
import { onMounted, ref } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import {
  deleteStore,
  fetchStore,
  updateStore,
  setStoreActive,
  StoreForm,
  type Store,
} from '../index';
import {
  fetchRooms,
  createRoom,
  deleteRoom,
  updateRoom,
  setRoomActive,
  RoomList,
  RoomForm,
  type Room,
} from '@/features/rooms';
import { AppPage, AppError, AppLoading, AppEmpty, confirmAction } from '@/app/components';
import { useAuthStore } from '@/features/auth';
import type { StoreWriteInput } from '@/features/stores/model';
import { collectPaginatedItems, getErrorMessage } from '@/shared/api';
const route = useRoute();
const router = useRouter();
const id = Number(route.params.id);
const store = ref<Store | null>(null);
const rooms = ref<Room[]>([]);
const loading = ref(true);
const error = ref('');
const actionError = ref('');
const actionBusy = ref(false);
const editingRoom = ref<Room | null>(null);
const auth = useAuthStore();
const canEditStore = ['super_admin', 'company_admin'].includes(auth.userRole ?? '');
const canManageRooms = ['super_admin', 'company_admin', 'store_manager'].includes(
  auth.userRole ?? '',
);
async function submitRoom(value: Parameters<typeof createRoom>[0]) {
  if (editingRoom.value) await updateRoom(editingRoom.value.id, value);
  else await createRoom(value);
  editingRoom.value = null;
}
async function submitStore(value: StoreWriteInput) {
  if (store.value) store.value = await updateStore(store.value.id, value);
}
async function toggleStore() {
  if (!store.value || actionBusy.value) return;
  const enabling = store.value.status !== 'active';
  if (
    !(await confirmAction({
      title: enabling ? '启用门店' : '停用门店',
      message: enabling
        ? '启用后门店将恢复正常业务使用。'
        : '停用可能影响该门店的排课、预约和人员操作。',
      confirmText: enabling ? '确认启用' : '确认停用',
      danger: !enabling,
    }))
  )
    return;
  actionBusy.value = true;
  actionError.value = '';
  try {
    store.value = await setStoreActive(store.value.id, store.value.status !== 'active');
  } catch (cause) {
    actionError.value = getErrorMessage(cause, '门店状态更新失败，请稍后重试');
  } finally {
    actionBusy.value = false;
  }
}
async function toggleRoom(room: Room) {
  if (actionBusy.value) return;
  const enabling = room.status !== 'active';
  if (
    !(await confirmAction({
      title: enabling ? '启用场地' : '停用场地',
      message: enabling ? '启用后场地可继续用于排课。' : '停用可能影响关联排课。',
      confirmText: enabling ? '确认启用' : '确认停用',
      danger: !enabling,
    }))
  )
    return;
  actionBusy.value = true;
  actionError.value = '';
  try {
    await setRoomActive(room.id, room.status !== 'active');
    await load();
  } catch (cause) {
    actionError.value = getErrorMessage(cause, '场地状态更新失败，请稍后重试');
  } finally {
    actionBusy.value = false;
  }
}
async function removeStore() {
  if (
    !store.value ||
    actionBusy.value ||
    !(await confirmAction({
      title: '删除门店',
      message: '删除后门店将无法恢复，并可能影响所属场地与历史业务数据。',
      confirmText: '确认删除',
      danger: true,
    }))
  )
    return;
  actionBusy.value = true;
  actionError.value = '';
  try {
    await deleteStore(store.value.id);
    await router.push('/admin/stores');
  } catch (cause) {
    actionError.value = getErrorMessage(cause, '门店删除失败，请检查关联业务数据');
  } finally {
    actionBusy.value = false;
  }
}
async function removeRoom(room: Room) {
  if (actionBusy.value) return;
  if (
    !(await confirmAction({
      title: '删除场地',
      message: `确认删除场地“${room.name}”？该操作无法恢复。`,
      confirmText: '确认删除',
      danger: true,
    }))
  )
    return;
  actionBusy.value = true;
  actionError.value = '';
  try {
    await deleteRoom(room.id);
    if (editingRoom.value?.id === room.id) editingRoom.value = null;
    await load();
  } catch (cause) {
    actionError.value = getErrorMessage(cause, '场地删除失败，请检查关联排课');
  } finally {
    actionBusy.value = false;
  }
}
async function load() {
  loading.value = true;
  error.value = '';
  try {
    const [s, storeRooms] = await Promise.all([
      fetchStore(id),
      collectPaginatedItems((page, pageSize) => fetchRooms({ storeId: id, page, pageSize })),
    ]);
    store.value = s;
    rooms.value = storeRooms;
  } catch {
    error.value = '加载门店详情失败';
  } finally {
    loading.value = false;
  }
}
onMounted(load);
</script>
<template>
  <AppPage :title="store?.name ?? '门店详情'"
    ><AppLoading v-if="loading" /><AppError
      v-else-if="error"
      :message="error"
      show-retry
      @retry="load" /><template v-else-if="store"
      ><p>{{ store.address }}</p>
      <p v-if="actionError" class="danger" role="alert">{{ actionError }}</p>
      <StoreForm v-if="canEditStore" :initial="store" :on-submit="submitStore" />
      <button v-if="canEditStore" type="button" :disabled="actionBusy" @click="toggleStore">
        {{ store.status === 'active' ? '停用门店' : '启用门店' }}
      </button>
      <button
        v-if="canEditStore"
        class="danger"
        type="button"
        :disabled="actionBusy"
        @click="removeStore"
      >
        {{ actionBusy ? '处理中…' : '删除门店' }}
      </button>
      <h2>场地</h2>
      <AppEmpty v-if="rooms.length === 0" description="暂无场地" /><RoomList
        v-else
        :rooms="rooms"
        :manageable="canManageRooms"
        :loading="actionBusy"
        @toggle="toggleRoom"
        @edit="editingRoom = $event"
        @remove="removeRoom" /><RoomForm
        v-if="canManageRooms"
        :key="editingRoom?.id ?? 'new'"
        :initial="editingRoom ?? undefined"
        :store-id="store.id"
        :on-submit="submitRoom"
        @success="load" /></template
  ></AppPage>
</template>
