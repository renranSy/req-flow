import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount } from '@vue/test-utils'
import { createPinia } from 'pinia'
import ElementPlus from 'element-plus'
import App from '../App.vue'
import { injectBridgeIntoHtml } from '../bridge/prototypeBridge'

describe('ReqFlow Frontend', () => {
  beforeEach(() => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({
        ok: true,
        json: async () => [],
      }),
    )
  })

  it('injects bridge runtime before closing body tag', () => {
    const html = '<!DOCTYPE html><html><body><button>Submit</button></body></html>'
    const injected = injectBridgeIntoHtml(html)
    expect(injected).toContain('data-reqflow-bridge="true"')
    expect(injected.indexOf('data-reqflow-bridge="true"')).toBeLessThan(injected.indexOf('</body>'))
  })

  it('mounts ReqFlow workbench shell properly', () => {
    const wrapper = mount(App, {
      global: {
        plugins: [createPinia(), ElementPlus],
      },
    })
    expect(wrapper.text()).toContain('ReqFlow')
    expect(wrapper.text()).toContain('编排')
    expect(wrapper.text()).toContain('演示')
  })
})
