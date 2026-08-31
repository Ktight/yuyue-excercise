import { onBeforeUnmount, onMounted, type Ref } from 'vue'
import { onBeforeRouteLeave } from 'vue-router'

export function useUnsavedChangesGuard(dirty:Ref<boolean>,bypass:Ref<boolean>,message='有尚未保存的修改，确定离开吗？'){
  const beforeUnload=(event:BeforeUnloadEvent)=>{if(!dirty.value||bypass.value)return;event.preventDefault();event.returnValue=''}
  onMounted(()=>window.addEventListener('beforeunload',beforeUnload))
  onBeforeUnmount(()=>window.removeEventListener('beforeunload',beforeUnload))
  onBeforeRouteLeave(()=>dirty.value&&!bypass.value?window.confirm(message):true)
}
