import { Panel, useReactFlow } from '@xyflow/react'
import {
  ChartColumn,
  Frame,
  ImagePlus,
  Maximize,
  Play,
  SmilePlus,
  Spline,
  StickyNote,
  Type,
  ZoomIn,
  ZoomOut,
} from 'lucide-react'
import { useRef } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { ToolButton } from '@/features/wiki/collab/ToolButton'
import type { Tool } from './actions'
import { FIT } from './types'
import { STICKERS } from './votes'

const TOOLS = [
  { kind: 'note', icon: StickyNote },
  { kind: 'text', icon: Type },
  { kind: 'frame', icon: Frame },
] as const

/** Beside the view's tools there is room for the words on a wide board only. */
const LABEL = '@max-4xl:sr-only'

/** What one puts on the board; each lands in the middle of what is seen. */
export function Tools({
  onAdd,
  onSticker,
  onImages,
  onConnect,
}: {
  onAdd: (kind: Tool) => void
  onSticker: (sign: string) => void
  onImages: (files: File[]) => void
  /** Undefined while there are not two things to connect. */
  onConnect?: () => void
}) {
  const { t } = useTranslation()
  const picker = useRef<HTMLInputElement>(null)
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
            <span className={LABEL}>{t(`boards.canvas.tools.${kind}`)}</span>
          </Button>
        ))}
        <Stickers onPick={onSticker} />
        <Button size="sm" variant="ghost" onClick={() => picker.current?.click()}>
          <ImagePlus aria-hidden />
          <span className={LABEL}>{t('boards.canvas.tools.image')}</span>
        </Button>
        <input
          ref={picker}
          type="file"
          accept="image/*"
          multiple
          hidden
          aria-label={t('boards.canvas.tools.image')}
          onChange={({ target }) => {
            onImages([...(target.files ?? [])])
            target.value = '' // the same file may be chosen again
          }}
        />
        <Button size="sm" variant="ghost" onClick={onConnect} disabled={!onConnect}>
          <Spline aria-hidden />
          <span className={LABEL}>{t('boards.canvas.tools.connect')}</span>
        </Button>
      </div>
    </Panel>
  )
}

function Stickers({ onPick }: { onPick: (sign: string) => void }) {
  const { t } = useTranslation()
  const picked = useRef(false)
  return (
    <DropdownMenu onOpenChange={(open) => open && (picked.current = false)}>
      <DropdownMenuTrigger asChild>
        <Button size="sm" variant="ghost">
          <SmilePlus aria-hidden />
          <span className={LABEL}>{t('boards.canvas.tools.sticker')}</span>
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent
        side="top"
        align="center"
        className="grid grid-cols-5"
        // The focus goes to the new sticker, not back to the button.
        onCloseAutoFocus={(event) => picked.current && event.preventDefault()}
      >
        {STICKERS.map((sign) => (
          <DropdownMenuItem
            key={sign}
            className="justify-center p-2 text-xl leading-none"
            onSelect={() => {
              picked.current = true
              onPick(sign)
            }}
          >
            {sign}
          </DropdownMenuItem>
        ))}
      </DropdownMenuContent>
    </DropdownMenu>
  )
}

/** How one looks at the board, for everybody. */
export function View({
  onPlay,
  onResults,
}: {
  /** Undefined while there is no frame. */
  onPlay?: () => void
  /** Undefined while nobody voted. */
  onResults?: () => void
}) {
  const { t } = useTranslation()
  const { zoomIn, zoomOut, fitView } = useReactFlow()
  return (
    // On a narrow board above what one puts on it, which takes the whole width there.
    <Panel position="bottom-left" className="z-10 @max-2xl:mb-18!">
      <div
        role="toolbar"
        aria-label={t('boards.canvas.zoom.label')}
        className="flex rounded-lg border bg-popover p-1 shadow-sm @max-2xl:flex-col"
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
        {onPlay && (
          <ToolButton label={t('boards.canvas.play.start')} icon={Play} onClick={onPlay} />
        )}
        {onResults && (
          <ToolButton
            label={t('boards.canvas.results.open')}
            icon={ChartColumn}
            onClick={onResults}
          />
        )}
      </div>
    </Panel>
  )
}
