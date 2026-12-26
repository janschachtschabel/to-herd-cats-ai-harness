import { CircleAlert, FileCheck, Loader2, Paperclip, X } from 'lucide-react'
import { useRef } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { errorMessage } from '@/lib/errors'
import type { Reading } from './reading'
import type { ChatFile } from './store'

export function PickFiles({ onPick }: { onPick: (files: File[]) => void }) {
  const { t } = useTranslation()
  const input = useRef<HTMLInputElement>(null)
  return (
    <>
      <input
        ref={input}
        type="file"
        multiple
        className="hidden"
        aria-label={t('assistant.files.add')}
        onChange={(event) => {
          onPick([...(event.target.files ?? [])])
          event.target.value = ''
        }}
      />
      <Button
        type="button"
        size="icon"
        variant="outline"
        aria-label={t('assistant.files.add')}
        title={t('assistant.files.add')}
        onClick={() => input.current?.click()}
      >
        <Paperclip aria-hidden />
      </Button>
    </>
  )
}

export function FileList({
  files,
  readings,
  onRemove,
}: {
  files: readonly ChatFile[]
  readings: readonly Reading[]
  onRemove: (key: string) => void
}) {
  const { t } = useTranslation()
  return (
    <div className="mb-2 flex flex-col gap-1">
      <ul aria-label={t('assistant.files.list')} className="flex flex-col gap-1">
        {files.map((file, i) => (
          <FileRow
            key={file.key}
            file={file}
            reading={readings[i] ?? 'uploading'}
            onRemove={() => onRemove(file.key)}
          />
        ))}
      </ul>
      <p className="text-xs text-muted-foreground">{t('assistant.files.where')}</p>
    </div>
  )
}

function FileRow({
  file,
  reading,
  onRemove,
}: {
  file: ChatFile
  reading: Reading
  onRemove: () => void
}) {
  const { t } = useTranslation()
  const busy = reading === 'uploading' || reading === 'converting'
  const Icon = busy ? Loader2 : reading === 'readable' ? FileCheck : CircleAlert
  return (
    <li className="flex items-center gap-2 rounded-md border px-2 py-1 text-sm">
      <Icon
        aria-hidden
        className={
          busy
            ? 'size-4 shrink-0 motion-safe:animate-spin'
            : reading === 'readable'
              ? 'size-4 shrink-0 text-emerald-700 dark:text-emerald-400'
              : 'size-4 shrink-0 text-amber-700 dark:text-amber-400'
        }
      />
      <div className="min-w-0 flex-1">
        <span className="block truncate font-medium">{file.name}</span>
        <span role="status" className="block text-xs text-muted-foreground">
          {file.error ? errorMessage(t, file.error) : t(`assistant.files.reading.${reading}`)}
        </span>
      </div>
      <Button
        type="button"
        size="icon"
        variant="ghost"
        aria-label={t('assistant.files.remove', { name: file.name })}
        onClick={onRemove}
      >
        <X aria-hidden />
      </Button>
    </li>
  )
}
