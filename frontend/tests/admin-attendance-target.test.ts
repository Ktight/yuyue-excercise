import { mount } from '@vue/test-utils'
import { createPinia } from 'pinia'
import Vant from 'vant'
import { describe, expect, it, vi } from 'vitest'

import { apiClient } from '@/api/client'
import ADM31 from '@/views/admin/pages/ADM31.vue'

describe('ADM31 target safety boundary',()=>{
  it('renders only disabled target controls and makes no schedule, booking, attendance or stats request',()=>{
    const get=vi.spyOn(apiClient,'get')
    const post=vi.spyOn(apiClient,'post')
    const wrapper=mount(ADM31,{global:{plugins:[createPinia(),Vant],stubs:{RouterLink:{template:'<a><slot /></a>'}}}})
    expect(wrapper.get('[data-target-layout="ADM31"]').text()).toContain('任一失败整批回滚')
    expect(wrapper.findAll('button,select,textarea,input').every(control=>control.attributes('disabled')!==undefined)).toBe(true)
    expect(get).not.toHaveBeenCalled();expect(post).not.toHaveBeenCalled()
  })
})
