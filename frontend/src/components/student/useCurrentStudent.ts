import { ref } from 'vue'

import { studentsApi, type StudentProfile } from '@/api/modules/members'

export function useCurrentStudent() {
  const student = ref<StudentProfile>()
  const loadingStudent = ref(false)
  const studentError = ref('')

  async function loadCurrentStudent() {
    loadingStudent.value = true
    studentError.value = ''
    try {
      const items = await studentsApi.getList()
      if (items.length !== 1) throw new Error('student-profile-cardinality')
      student.value = items[0]
      return items[0]
    } catch {
      student.value = undefined
      studentError.value = '本人学员档案缺失、重复或当前不可访问，请联系管理员处理。'
      return undefined
    } finally {
      loadingStudent.value = false
    }
  }

  return { student, loadingStudent, studentError, loadCurrentStudent }
}
