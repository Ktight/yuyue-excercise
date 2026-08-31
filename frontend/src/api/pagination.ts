import { apiClient } from '@/api/client'

export interface PaginatedResponse<T> {
  count?: number
  next?: string | null
  previous?: string | null
  results: T[]
}

export async function getAllPages<T>(url:string,params?:object,includeUndefinedConfig=false){
  const first=params===undefined&&!includeUndefinedConfig
    ?await apiClient.get<PaginatedResponse<T>>(url)
    :await apiClient.get<PaginatedResponse<T>>(url,{params})
  const results=[...first.data.results]
  const count=first.data.count
  if(!first.data.next||count===undefined||results.length>=count)return results
  for(let page=2;results.length<count;page+=1){
    const response=await apiClient.get<PaginatedResponse<T>>(url,{params:{...(params??{}),page}})
    results.push(...response.data.results)
    if(!response.data.next||!response.data.results.length)break
  }
  return results
}
