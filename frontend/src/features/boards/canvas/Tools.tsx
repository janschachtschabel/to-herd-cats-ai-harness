import { Panel, useReactFlow } from '@xyflow/react'
import { Frame, Maximize, Spline, StickyNote, Type, ZoomIn, ZoomOut } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { ToolButton } from '@/features/wiki/collab/ToolButton'
import type { Tool } from './actions'
import { FIT } from './types'

const TOOLS = [
  { kind: 'note', icon: StickyNote },
  { kind: 'text', icon: Type },
  { kind: 'frame', icon: Frame },
] as const

/** What one puts on the board; each lands in the middle of what is seen. */
export function Tools({
  onAdd,
  onConnect,
}: {
  onAdd: (kind: Tool) => void
  /** Undefined while there are not two things to connect. */
  onConnect?: () => void
}) {
  const { t } = useTranslation()
  return (
    <Panel position="bottom-center" className="z-10">
      <div
        role="toolbar"
        aria-label={t('boards.canvas.tools.label')}
        className="flex gap-1 rounded-lg border bg-popover p-1 shadow-sm"
      >
        {TOOLS.map(({ kind, icon: Icon }) => (
          <Button
            key={kind}
            size="sm"
            variant={kind === 'note' ? 'default' : 'ghost'}
            onClick={() => onAdd(kind)}
          >
            <Icon aria-hidden />
            <span className="max-sm:sr-only">{t(`boards.canvas.tools.${kind}`)}</span>
          </Button>
        ))}
        <Button size="sm" variant="ghost" onClick={onConnect} disabled={!onConnect}>
          <Spline aria-hidden />
          <span className="max-sm:sr-only">{t('boards.canvas.tools.connect')}</span>
        </Button>
      </div>
    </Panel>
  )
}

export function Zoom() {
  const { t } = useTranslation()
  const { zoomIn, zoomOut, fitView } = useReactFlow()
  return (
    <Panel position="bottom-left" className="z-10">
      <div
        role="toolbar"
        aria-label={t('boards.canvas.zoom.label')}
        className="flex rounded-lg border bg-popover p-1 shadow-sm max-sm:flex-col"
      >
        <ToolButton
          label={t('boards.canvas.zoom.out')}
          icon={ZoomOut}
          onClick={() => void zoomOut()}
        />
        <ToolButton
          label={t('boards.canvas.zoom.in')}
          icon={ZoomIn}
          onClick={() => void zoomIn()}
        />
        <ToolButton
          label={t('boards.canvas.zoom.fit')}
          icon={Maximize}
          onClick={() => void fitView(FIT)}
        />
      </div>
    </Panel>
  )
}
