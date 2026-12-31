import { screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import { makeMe, mockApi } from '@/test/api'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

const ID = '00000000-0000-7000-8000-00000000c4a7'

test.each(['/chat', `/chat/${ID}`])(
  'whoever has no AI reads at %s why there is no chat',
  async (path) => {
    const api = mockApi(shellRoutes(makeMe([])))
    await renderApp(path)
    expect(await screen.findByRole('heading', { level: 1, name: 'KI-Chat' })).toBeVisible()
    expect(screen.getByText(/Für dich ist keine KI freigeschaltet/)).toBeVisible()
    expect(api.find('GET', '/api/assistant/chats')).toHaveLength(0)
  },
)
