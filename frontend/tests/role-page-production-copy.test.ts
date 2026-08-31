import { describe, expect, it } from 'vitest'

const sources = import.meta.glob<string>([
  '../src/views/trainer/**/*.vue',
  '../src/views/student/**/*.vue',
  '../src/components/trainer/**/*.vue',
  '../src/components/student/**/*.vue',
], { eager:true, query:'?raw', import:'default' })

const technicalCopy = /真实空态|接口|端点|后端|前端|客户端|服务端|状态码|目标态|骨架|\b(?:API|V2|HTTP|LIVE-V2|TARGET|OpenAPI)\b|Phase\s*\d+|student_feedback/
const visibleEnumCopy = /\b(?:draft|published|cancelled|completed|booked|stored_value)\b/

describe('trainer and student production copy', () => {
  it.each(Object.entries(sources))('%s contains no user-facing implementation terminology', (_path, source) => {
    expect(source).not.toMatch(technicalCopy)

    const templateStart = source.indexOf('<template')
    const templateEnd = source.lastIndexOf('</template>')
    const template = templateStart >= 0 && templateEnd > templateStart
      ? source.slice(templateStart, templateEnd)
      : ''
    const staticVisibleText = template
      .replace(/\{\{[\s\S]*?\}\}/g, ' ')
      .replace(/<[^>]*>/g, ' ')

    expect(staticVisibleText).not.toMatch(visibleEnumCopy)
  })
})
