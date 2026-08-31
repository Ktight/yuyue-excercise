import { flushPromises, mount } from '@vue/test-utils'
import Vant from 'vant'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { mediaApi } from '@/api/modules/media'
import PrivateImageUploader from '@/components/common/PrivateImageUploader.vue'

vi.mock('@/api/modules/media', () => ({
  mediaApi: {
    uploadImage: vi.fn(),
    getAccess: vi.fn(),
    discard: vi.fn(),
  },
}))

describe('PrivateImageUploader', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    Object.defineProperty(URL, 'createObjectURL', { value: vi.fn((file: File) => `blob:${file.name}`), configurable: true })
    Object.defineProperty(URL, 'revokeObjectURL', { value: vi.fn(), configurable: true })
  })

  it('keeps successful references when another independently uploaded file fails', async () => {
    vi.mocked(mediaApi.uploadImage).mockImplementation(async (file) => {
      if (file.name === 'bad.png') throw new Error('storage failure')
      return {
        reference: 'media:0123456789abcdef0123456789abcdef',
        purpose: 'body_assessment', state: 'available', object_id: null,
        content_type: 'image/png', file_size: file.size,
        access_url: '/original', thumbnail_access_url: '/thumbnail',
        expires_at: '2026-08-25T12:00:00Z',
      }
    })
    const wrapper = mount(PrivateImageUploader, {
      props: { modelValue: [], purpose: 'body_assessment', maxCount: 9 },
      global: { plugins: [Vant] },
    })
    const input = wrapper.get('input[type="file"]')
    const files = [
      new File(['ok'], 'ok.png', { type: 'image/png' }),
      new File(['bad'], 'bad.png', { type: 'image/png' }),
    ]
    Object.defineProperty(input.element, 'files', { value: files, configurable: true })
    await input.trigger('change')
    await flushPromises()

    expect(mediaApi.uploadImage).toHaveBeenCalledTimes(2)
    expect(wrapper.emitted('update:modelValue')?.at(-1)).toEqual([
      ['media:0123456789abcdef0123456789abcdef'],
    ])
    expect(wrapper.text()).toContain('上传失败')
    expect(wrapper.text()).toContain('已上传')
  })

  it('resolves existing references through a temporary thumbnail URL', async () => {
    vi.mocked(mediaApi.getAccess).mockResolvedValue({
      reference: 'media:fedcba9876543210fedcba9876543210',
      purpose: 'course_template_cover', state: 'available', object_id: 3,
      content_type: 'image/jpeg', file_size: 9,
      access_url: '/original', thumbnail_access_url: '/temporary-thumbnail',
      expires_at: '2026-08-25T12:00:00Z',
    })
    const wrapper = mount(PrivateImageUploader, {
      props: {
        modelValue: ['media:fedcba9876543210fedcba9876543210'],
        purpose: 'course_template_cover', maxCount: 1,
      },
      global: { plugins: [Vant] },
    })
    await flushPromises()
    expect(wrapper.get('img').attributes('src')).toBe('/temporary-thumbnail')
    expect(wrapper.find('input[type="file"]').exists()).toBe(false)
  })

  it('marks a newly uploaded avatar bound so later removal and unmount never discard it',async()=>{
    const reference='media:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'
    vi.mocked(mediaApi.uploadImage).mockResolvedValue({reference,purpose:'avatar',state:'available',object_id:null,content_type:'image/png',file_size:2,access_url:'/original',thumbnail_access_url:'/temporary',expires_at:'2099-01-01T00:00:00Z'})
    const wrapper=mount(PrivateImageUploader,{props:{modelValue:[],purpose:'avatar',maxCount:1},global:{plugins:[Vant]}})
    const input=wrapper.get('input[type="file"]');Object.defineProperty(input.element,'files',{value:[new File(['ok'],'avatar.png',{type:'image/png'})],configurable:true});await input.trigger('change');await flushPromises()
    ;(wrapper.vm as unknown as {markBound:(references:string[])=>void}).markBound([reference])
    await wrapper.get('.media-item button.danger').trigger('click');wrapper.unmount();await flushPromises()
    expect(mediaApi.discard).not.toHaveBeenCalled()
  })

  it('discards only an explicitly abandoned unbound session upload',async()=>{
    const reference='media:bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb'
    vi.mocked(mediaApi.uploadImage).mockResolvedValue({reference,purpose:'avatar',state:'available',object_id:null,content_type:'image/png',file_size:2,access_url:'/original',thumbnail_access_url:'/temporary',expires_at:'2099-01-01T00:00:00Z'})
    const wrapper=mount(PrivateImageUploader,{props:{modelValue:[],purpose:'avatar',maxCount:1},global:{plugins:[Vant]}})
    const input=wrapper.get('input[type="file"]');Object.defineProperty(input.element,'files',{value:[new File(['ok'],'avatar.png',{type:'image/png'})],configurable:true});await input.trigger('change');await flushPromises();await wrapper.get('.media-item button.danger').trigger('click');await flushPromises()
    expect(mediaApi.discard).toHaveBeenCalledWith(reference)
  })

  it.each([
    [{isAxiosError:true,response:{status:413,data:{error:{code:'too_large',message:'raw 413'}}}},'图片超过 10 MiB'],
    [{isAxiosError:true,response:{status:503,data:{error:{code:'storage_unavailable',message:'raw 503'}}}},'图片服务暂时不可用'],
    [{isAxiosError:true,request:{}},'无法连接图片服务'],
  ])('shows a safe avatar upload failure without backend details',async(error,expected)=>{
    vi.mocked(mediaApi.uploadImage).mockRejectedValue(error)
    const wrapper=mount(PrivateImageUploader,{props:{modelValue:[],purpose:'avatar',maxCount:1},global:{plugins:[Vant]}})
    const input=wrapper.get('input[type="file"]');Object.defineProperty(input.element,'files',{value:[new File(['ok'],'avatar.png',{type:'image/png'})],configurable:true});await input.trigger('change');await flushPromises()
    expect(wrapper.text()).toContain(expected);expect(wrapper.text()).not.toContain('raw');expect(wrapper.text()).not.toContain('storage_unavailable')
  })

  it('rejects zero-byte, unsupported, and over-10-MiB avatar files before upload',async()=>{
    const wrapper=mount(PrivateImageUploader,{props:{modelValue:[],purpose:'avatar',maxCount:3},global:{plugins:[Vant]}})
    const input=wrapper.get('input[type="file"]');Object.defineProperty(input.element,'files',{value:[new File([],'empty.png',{type:'image/png'}),new File(['x'],'bad.gif',{type:'image/gif'}),new File([new Uint8Array(10*1024*1024+1)],'huge.webp',{type:'image/webp'})],configurable:true});await input.trigger('change');await flushPromises()
    expect(mediaApi.uploadImage).not.toHaveBeenCalled();expect(wrapper.text()).toContain('仅支持 JPEG、PNG 或 WebP');expect(wrapper.text()).toContain('单张图片必须大于 0 且不超过 10 MiB')
  })

  it('re-resolves a temporary URL when the image fails to load',async()=>{
    const reference='media:cccccccccccccccccccccccccccccccc'
    vi.mocked(mediaApi.getAccess).mockResolvedValueOnce({reference,purpose:'avatar',state:'available',object_id:1,content_type:'image/jpeg',file_size:2,access_url:'/one',thumbnail_access_url:'/temporary-one',expires_at:'2099-01-01T00:00:00Z'}).mockResolvedValueOnce({reference,purpose:'avatar',state:'available',object_id:1,content_type:'image/jpeg',file_size:2,access_url:'/two',thumbnail_access_url:'/temporary-two',expires_at:'2099-01-01T00:00:00Z'})
    const wrapper=mount(PrivateImageUploader,{props:{modelValue:[reference],purpose:'avatar',maxCount:1},global:{plugins:[Vant]}});await flushPromises();await wrapper.get('img').trigger('error');await flushPromises()
    expect(mediaApi.getAccess).toHaveBeenCalledTimes(2);expect(wrapper.get('img').attributes('src')).toBe('/temporary-two')
  })
})
