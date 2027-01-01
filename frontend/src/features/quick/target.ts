import { useNavigate } from '@tanstack/react-router'
import type { QuickTarget } from './queries'

/** Where a page (by its id, so it holds when it moved) or a ticket opens. */
export function useOpenTarget() {
  const navigate = useNavigate()
  return ({ id, number }: QuickTarget) =>
    void (number === null
      ? navigate({ to: '/go/page/$pageId', params: { pageId: id }, search: { file: true } })
      : navigate({ to: '/tickets/$number', params: { number: String(number) } }))
}
