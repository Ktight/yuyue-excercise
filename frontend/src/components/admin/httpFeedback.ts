import axios from 'axios'

export interface AdminHttpFeedback {
  status: number | 'network'
  title: string
  message: string
  action: 'retry' | 'back' | 'login' | 'edit' | 'replace-media' | 'none'
}

function serverMessage(error: unknown) {
  if (!axios.isAxiosError(error)) return ''
  const data = error.response?.data as { error?: { message?: string }; detail?: string } | undefined
  return data?.error?.message || data?.detail || ''
}

export function toAdminHttpFeedback(error: unknown): AdminHttpFeedback {
  if (!axios.isAxiosError(error) || !error.response) {
    return { status:'network',title:'网络连接失败',message:'未能连接服务，请保留当前内容并稍后重试。',action:'retry' }
  }
  const status = error.response.status
  const detail = serverMessage(error)
  const known: Record<number, Omit<AdminHttpFeedback,'status'>> = {
    400:{title:'请检查填写内容',message:detail||'部分内容格式不正确，请修改后重试。',action:'edit'},
    401:{title:'会话已失效',message:detail||'请重新登录后继续。',action:'login'},
    403:{title:'当前范围无权操作',message:detail||'操作已隐藏或页面转为只读。',action:'back'},
    404:{title:'对象不存在或不可见',message:detail||'对象可能已变化，返回列表刷新后再试。',action:'back'},
    405:{title:'该操作未开放',message:detail||'当前页面暂不支持这项操作。',action:'none'},
    409:{title:'状态发生冲突',message:detail||'当前状态已发生变化，请刷新后重试。',action:'retry'},
    413:{title:'图片超过 10 MiB',message:detail||'请更换或移除失败文件。',action:'replace-media'},
    503:{title:'媒体服务暂不可用',message:detail||'保留已成功项目，稍后单项重试。',action:'retry'},
  }
  return { status, ...(known[status] ?? {title:'服务暂不可用',message:detail||'请稍后重试。',action:'retry'}) }
}
