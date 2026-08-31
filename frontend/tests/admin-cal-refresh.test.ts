import { shallowMount } from '@vue/test-utils'
import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'

import { adminPageIds } from '@/views/admin/adminPageCatalog'
import AdminPageRenderer from '@/views/admin/AdminPageRenderer.vue'

const calRefreshCss = readFileSync('src/views/admin/adminCalRefresh.css', 'utf8')

describe('Cal-style admin visual boundary', () => {
  it('wraps all 40 admin pages in one visual boundary without changing their page identity', () => {
    expect(adminPageIds).toHaveLength(40)
    for (const pageId of adminPageIds) {
      const wrapper = shallowMount(AdminPageRenderer, { props: { pageId } })
      expect(wrapper.get('.admin-page-renderer').attributes('data-admin-page'), pageId).toBe(pageId)
    }
  })

  it('keeps the refresh scoped to admin pages and encodes the selected Cal surface contract', () => {
    expect(calRefreshCss).toContain('.admin-page-renderer')
    expect(calRefreshCss).toContain('--cal-ink: var(--color-text)')
    expect(calRefreshCss).toContain('--cal-hairline: var(--color-border)')
    expect(calRefreshCss).toContain('background: var(--cal-ink) !important')
    expect(calRefreshCss).toContain('border-radius: 12px !important')
    expect(calRefreshCss).not.toContain('linear-gradient')
  })

  it('contains a narrow-screen contract that prevents admin content from widening the viewport', () => {
    expect(calRefreshCss).toContain('@media (max-width: 560px)')
    expect(calRefreshCss).toContain('overflow-x: clip')
    expect(calRefreshCss).toContain('grid-template-columns: minmax(0, 1fr) !important')
  })
})
