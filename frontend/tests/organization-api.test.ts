import { afterEach, describe, expect, it, vi } from 'vitest'

import { apiClient } from '@/api/client'
import { companiesApi, emptyWeeklyBusinessHours, roomsApi, storesApi, type CompanyCreate, type StoreUpdate, type StoreWrite } from '@/api/modules/companies'

const companyCreate: CompanyCreate = {
  name: '新公司', contact_name: '负责人', contact_mobile: '13800000000',
  contract_starts_on: '2026-01-01', contract_ends_on: '2026-12-31',
}
const storeCreate: StoreWrite = {
  company_id: 1, name: '中心店', address: '中心路 1 号',
  weekly_business_hours: emptyWeeklyBusinessHours(),
}
const storeUpdate: StoreUpdate = { status: 'disabled' }

// @ts-expect-error company creation cannot set response/lifecycle fields
const invalidCompanyCreate: CompanyCreate = { ...companyCreate, status: 'active', registration_slug: 'manual' }
// @ts-expect-error response compatibility business_hours is never writable
const invalidStoreCreate: StoreWrite = { ...storeCreate, business_hours: '' }
// @ts-expect-error a store cannot be moved between companies during update
const invalidStoreUpdate: StoreUpdate = { company_id: 2 }
void invalidCompanyCreate; void invalidStoreCreate; void invalidStoreUpdate
if (false) {
  // @ts-expect-error organization collection endpoints do not accept query parameters
  void companiesApi.getList({ company_id:'1' })
  // @ts-expect-error store collection endpoint does not accept company_id
  void storesApi.getList({ company_id:'1' })
  // @ts-expect-error room collection endpoint does not accept store_id
  void roomsApi.getList({ store_id:'2' })
}

describe('organization API contract', () => {
  afterEach(() => vi.restoreAllMocks())

  it('uses the published V2 company, store and room endpoints', async () => {
    const get = vi.spyOn(apiClient, 'get').mockResolvedValue({ data: { results: [] } })
    const post = vi.spyOn(apiClient, 'post').mockResolvedValue({ data: { id: '1' } })
    const patch = vi.spyOn(apiClient, 'patch').mockResolvedValue({ data: { id: '1' } })
    const remove = vi.spyOn(apiClient, 'delete').mockResolvedValue({ data: undefined })

    await companiesApi.getList()
    await companiesApi.getDetail('1')
    await companiesApi.create(companyCreate)
    await companiesApi.update('1', { contact_name: '新联系人' })
    await companiesApi.delete('1')
    await storesApi.getList()
    await storesApi.getDetail('2')
    await storesApi.create(storeCreate)
    await storesApi.update('2', storeUpdate)
    await storesApi.delete('2')
    await roomsApi.getList()
    await roomsApi.getDetail('3')
    await roomsApi.create({ store_id: 2, name: '阳光教室', capacity: 10, facilities: [] })
    await roomsApi.update('3', { capacity: 12 })
    await roomsApi.delete('3')

    expect(get).toHaveBeenNthCalledWith(1, 'companies/')
    expect(get).toHaveBeenNthCalledWith(2, 'companies/1/')
    expect(get).toHaveBeenNthCalledWith(3, 'stores/')
    expect(get).toHaveBeenNthCalledWith(4, 'stores/2/')
    expect(get).toHaveBeenNthCalledWith(5, 'rooms/')
    expect(get).toHaveBeenNthCalledWith(6, 'rooms/3/')
    expect(post).toHaveBeenNthCalledWith(1, 'companies/', companyCreate)
    expect(post).toHaveBeenNthCalledWith(2, 'stores/', storeCreate)
    expect(post).toHaveBeenNthCalledWith(3, 'rooms/', { store_id: 2, name: '阳光教室', capacity: 10, facilities: [] })
    expect(patch).toHaveBeenCalledWith('companies/1/', { contact_name: '新联系人' })
    expect(patch).toHaveBeenCalledWith('stores/2/', storeUpdate)
    expect(patch).toHaveBeenCalledWith('rooms/3/', { capacity:12 })
    expect(remove).toHaveBeenNthCalledWith(1, 'companies/1/')
    expect(remove).toHaveBeenNthCalledWith(2, 'stores/2/')
    expect(remove).toHaveBeenNthCalledWith(3, 'rooms/3/')
  })
})
