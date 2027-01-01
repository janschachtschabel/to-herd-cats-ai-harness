import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useRouter } from '@tanstack/react-router'
import { useTranslation } from 'react-i18next'
import { api, unwrap, type TreeNode } from '@/lib/api'
import { errorMessage } from '@/lib/errors'
import { notify } from '@/lib/notify'
import { notifyWithUndo } from '@/lib/undo'
import { invalidateTree, storePage } from '../queries'
import { pathAfter, placeOf, type Place } from './treeDrop'

const EDITING: unknown[] = ['live', 'edit']

/** Moves a page let go in the tree. Its version is read then: the tree does not know it.
 *  Says where it went and offers to put it back. */
export function useDropPage(spaceId: string, nodes: readonly TreeNode[]) {
  const { t } = useTranslation()
  const queryClient = useQueryClient()
  const router = useRouter()

  const move = async (id: string, place: Place) => {
    const params = { params: { path: { page_id: id } } }
    const before = unwrap(await api.GET('/api/pages/{page_id}', params))
    const moved = unwrap(
      await api.POST('/api/pages/{page_id}/move', {
        ...params,
        body: { ...place, version: before.version },
      }),
    )
    storePage(queryClient, moved)
    follow(before.path, moved.path)
    // Paths below the page changed too.
    void queryClient.invalidateQueries({ queryKey: ['wiki', 'path', spaceId] })
    await invalidateTree(queryClient, spaceId)
  }

  /** The page one is on may have a new address now. An open editor stays where it is: it
   *  learns by itself that its page moved. */
  function follow(from: string, to: string) {
    const shown = router.state.matches.at(-1)
    const params = (shown?.params ?? {}) as { spaceId?: string; _splat?: string }
    const view = (shown?.search as { view?: unknown } | undefined)?.view
    const path = pathAfter(from, to, params._splat ?? '')
    if (path === null || params.spaceId !== spaceId || EDITING.includes(view)) return
    void router.navigate({
      to: '/spaces/$spaceId/p/$',
      params: { spaceId, _splat: path },
      search: true,
      replace: true,
    })
  }

  return useMutation({
    mutationFn: async ({ id, place }: { id: string; place: Place }) => {
      const title = nodes.find((node) => node.id === id)?.title ?? ''
      const parent = nodes.find((node) => node.id === place.parent_id)?.title
      const before = placeOf(nodes, id)
      await move(id, place)
      const where =
        before?.parent_id === place.parent_id
          ? t('wiki.move.reordered', { title })
          : parent === undefined
            ? t('wiki.move.toTop', { title })
            : t('wiki.move.below', { title, parent })
      if (!before) return notify({ id: 'move-page', text: where })
      notifyWithUndo(t, {
        id: 'move-page',
        text: where,
        undone: t('wiki.move.back', { title }),
        undo: () => move(id, before),
      })
    },
    onError: (error) => {
      notify({ id: 'move-page', text: errorMessage(t, error), tone: 'error' })
      void invalidateTree(queryClient, spaceId)
    },
  })
}
