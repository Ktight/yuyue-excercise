import axios from 'axios'

export interface SafeFormFailure {
  message: string
  fields: Record<string,string>
}

export function safeFormFailure(error:unknown, fieldMap:Record<string,string>, fallback='操作未完成，请稍后重试。'):SafeFormFailure{
  if(!axios.isAxiosError(error))return {message:fallback,fields:{}}
  if(!error.response)return {message:'无法连接服务器，请检查网络后重试。',fields:{}}
  const status=error.response.status
  const message=status===400?'请检查标记字段后重试。'
    :status===403?'当前账号无权执行此操作。'
      :status===404?'相关资料不存在或已不可访问。'
        :status===409?'资料已发生变化，请重新加载后再试。'
          :status>=500?'服务暂时不可用，请稍后重试。':fallback
  const data=error.response.data as {error?:{details?:{fields?:Record<string,unknown>}}}|undefined
  const fields:Record<string,string>={}
  for(const [backend,frontend] of Object.entries(fieldMap)){
    const raw=data?.error?.details?.fields?.[backend]
    const first=Array.isArray(raw)?raw[0]:raw
    const text=typeof first==='string'?first:first&&typeof first==='object'&&'message' in first&&typeof first.message==='string'?first.message:null
    if(text)fields[frontend]=text
  }
  return {message,fields}
}
