<script setup lang="ts">
import { computed } from 'vue'

import AdminAccountsWorkspace from '@/components/admin/AdminAccountsWorkspace.vue'
import AdminClassRecordsWorkspace from '@/components/admin/AdminClassRecordsWorkspace.vue'
import AdminClassTemplatesWorkspace from '@/components/admin/AdminClassTemplatesWorkspace.vue'
import AdminCourseTemplatesWorkspace from '@/components/admin/AdminCourseTemplatesWorkspace.vue'
import AdminDashboardWorkspace from '@/components/admin/AdminDashboardWorkspace.vue'
import AdminOrganizationWorkspace from '@/components/admin/AdminOrganizationWorkspace.vue'
import AdminRegistrationWorkspace from '@/components/admin/AdminRegistrationWorkspace.vue'
import AdminStudentsWorkspace from '@/components/admin/AdminStudentsWorkspace.vue'
import AdminTargetWorkspace from '@/components/admin/AdminTargetWorkspace.vue'
import AdminTrainingPlansWorkspace from '@/components/admin/AdminTrainingPlansWorkspace.vue'
import AdminFeedbackReportsWorkspace from '@/components/admin/AdminFeedbackReportsWorkspace.vue'
import AdminWorkspacePage from '@/components/admin/AdminWorkspacePage.vue'
import Booking from '@/views/trainer/Booking.vue'
import Schedule from '@/views/trainer/Schedule.vue'
import ScheduleForm from '@/views/trainer/ScheduleForm.vue'
import type { AdminPageId } from './adminPageCatalog'

const props = defineProps<{ pageId: AdminPageId }>()
const organizationModes = { ADM02:'company-list',ADM03:'company-detail',ADM04:'company-editor',ADM05:'store-list',ADM06:'store-detail',ADM07:'store-editor',ADM08:'room-list',ADM09:'room-detail',ADM10:'room-editor' } as const
const accountModes = { ADM11:'list',ADM13:'editor' } as const
const studentModes = { ADM18:'list',ADM19:'detail',ADM20:'assessments',ADM21:'assessment-editor',ADM22:'membership' } as const
const courseModes = { ADM23:'list',ADM24:'detail',ADM25:'editor' } as const
const organizationMode = computed(() => organizationModes[props.pageId as keyof typeof organizationModes])
const accountMode = computed(() => accountModes[props.pageId as keyof typeof accountModes])
const studentMode = computed(() => studentModes[props.pageId as keyof typeof studentModes])
const courseMode = computed(() => courseModes[props.pageId as keyof typeof courseModes])
const classRecordModes = { ADM33:'list',ADM34:'detail' } as const
const classTemplateModes = { ADM35:'list',ADM36:'editor' } as const
const classRecordMode = computed(() => classRecordModes[props.pageId as keyof typeof classRecordModes])
const classTemplateMode = computed(() => classTemplateModes[props.pageId as keyof typeof classTemplateModes])
const isScheduleList = computed(() => props.pageId === 'ADM26')
const isBookingWorkspace = computed(() => props.pageId === 'ADM27' || props.pageId === 'ADM30')
const isScheduleForm = computed(() => props.pageId === 'ADM28' || props.pageId === 'ADM29')
const registrationModes = { ADM14:'list',ADM15:'review' } as const
const registrationMode = computed(() => registrationModes[props.pageId as keyof typeof registrationModes])
const outcomeModes = { ADM37:'feedback-list',ADM38:'feedback-detail',ADM39:'report-list',ADM40:'report-detail' } as const
const outcomeMode = computed(() => outcomeModes[props.pageId as keyof typeof outcomeModes])
const targetPageIds = new Set<AdminPageId>(['ADM12','ADM16','ADM17','ADM31'])
const isStructuredTarget = computed(() => targetPageIds.has(props.pageId))
</script>

<template>
  <div class="admin-page-renderer" :data-admin-page="pageId">
    <Schedule v-if="isScheduleList" />
    <Booking v-else-if="isBookingWorkspace" />
    <ScheduleForm v-else-if="isScheduleForm" />
    <AdminWorkspacePage v-else :page-id="pageId">
      <AdminRegistrationWorkspace v-if="registrationMode" :mode="registrationMode" />
      <AdminClassRecordsWorkspace v-else-if="classRecordMode" :mode="classRecordMode"/>
      <AdminClassTemplatesWorkspace v-else-if="classTemplateMode" :mode="classTemplateMode"/>
      <AdminDashboardWorkspace v-else-if="pageId==='ADM01'"/>
      <AdminTrainingPlansWorkspace v-else-if="pageId==='ADM32'"/>
      <AdminFeedbackReportsWorkspace v-else-if="outcomeMode" :mode="outcomeMode"/>
      <AdminTargetWorkspace v-else-if="isStructuredTarget" :page-id="pageId" />
      <AdminOrganizationWorkspace v-else-if="organizationMode" :mode="organizationMode" />
      <AdminAccountsWorkspace v-else-if="accountMode" :mode="accountMode" />
      <AdminStudentsWorkspace v-else-if="studentMode" :mode="studentMode" />
      <AdminCourseTemplatesWorkspace v-else-if="courseMode" :mode="courseMode" />
    </AdminWorkspacePage>
  </div>
</template>

<style src="./adminCalRefresh.css"></style>
