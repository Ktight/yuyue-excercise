import { afterEach, describe, expect, it, vi } from 'vitest'
import { apiClient } from '@/api/client'
import { classMediaApi, classRecordsApi, classTemplatesApi, emptyPoseSequence, type BatchClassRecordCreate, type ClassRecordUpdate } from '@/api/modules/training'

describe('Phase 8 class record API contracts', () => {
  afterEach(()=>vi.restoreAllMocks())

  it('uses literal record, batch and template paths', async () => {
    const get=vi.spyOn(apiClient,'get').mockResolvedValue({data:{results:[]}})
    const post=vi.spyOn(apiClient,'post').mockResolvedValue({data:{results:[]}})
    await classRecordsApi.list({schedule_id:8,status:'draft'})
    await classRecordsApi.batchCreate({schedule_id:8,common_data:{theme:'团课'},student_overrides:{}})
    await classTemplatesApi.list({scope:'personal',status:'active'})
    expect(get).toHaveBeenCalledWith('class-records/',{params:{schedule_id:8,status:'draft'}})
    expect(post).toHaveBeenCalledWith('class-records/batch/',{schedule_id:8,common_data:{theme:'团课'},student_overrides:{}})
    expect(get).toHaveBeenCalledWith('class-templates/',{params:{scope:'personal',status:'active'}})
  })

  it('rejects unpublished batch selectors and immutable record bindings at compile time',()=>{
    const invalidBatch:BatchClassRecordCreate={
      schedule_id:8,
      common_data:{theme:'团课'},
      // @ts-expect-error the server derives every eligible attendance from the schedule
      attendance_ids:[1,2],
    }
    const invalidUpdate:ClassRecordUpdate={
      theme:'更新主题',
      // @ts-expect-error attendance binding is immutable after record creation
      attendance_id:3,
    }
    expect(invalidBatch).toHaveProperty('attendance_ids')
    expect(invalidUpdate).toHaveProperty('attendance_id')
  })

  it('uses the literal detail path and exact template mutation bodies',async()=>{
    const get=vi.spyOn(apiClient,'get').mockResolvedValue({data:{id:'11'}}),post=vi.spyOn(apiClient,'post').mockResolvedValue({data:{id:'11'}}),patch=vi.spyOn(apiClient,'patch').mockResolvedValue({data:{id:'11'}}),remove=vi.spyOn(apiClient,'delete').mockResolvedValue({data:undefined})
    const create={name:'个人流动',scope:'personal' as const,course_template_id:31,pose_sequence:emptyPoseSequence(),notes_template:'稳定呼吸'}
    await classTemplatesApi.get('11');await classTemplatesApi.create(create);await classTemplatesApi.update('11',{name:'新名称'});await classTemplatesApi.remove('11')
    expect(get).toHaveBeenCalledWith('class-templates/11/');expect(post).toHaveBeenCalledWith('class-templates/',create);expect(patch).toHaveBeenCalledWith('class-templates/11/',{name:'新名称'});expect(remove).toHaveBeenCalledWith('class-templates/11/')
  })

  it('uploads each media file in its own multipart request', async () => {
    const post=vi.spyOn(apiClient,'post').mockResolvedValue({data:{id:'9'}})
    const file=new File(['image'],'pose.png',{type:'image/png'})
    await classMediaApi.upload('4',file)
    expect(post).toHaveBeenCalledWith('class-records/4/media/',expect.any(FormData))
    const body=post.mock.calls[0][1] as FormData
    expect(body.get('file')).toBe(file)
  })

  it('provides a fresh three-group pose structure per form', () => {
    const first=emptyPoseSequence(),second=emptyPoseSequence()
    first.main.push({name:'战士二式',duration:5,notes:'',variations:'',assists:''})
    expect(second).toEqual({warmup:[],main:[],cooldown:[]})
  })
})
