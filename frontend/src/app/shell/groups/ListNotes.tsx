import { useTranslation } from 'react-i18next'
import { Skeleton } from '@/components/ui/skeleton'

export function ListLoading() {
  const { t } = useTranslation()
  return (
    <div role="status" aria-label={t('states.loading')} className="flex flex-col gap-1 px-2">
      <Skeleton className="h-6" />
      <Skeleton className="h-6" />
    </div>
  )
}

export function ListFailed({ text }: { text: string }) {
  return <p className="px-2 text-xs text-destructive">{text}</p>
}

export function ListEmpty({ text }: { text: string }) {
  return <p className="px-2 text-xs text-sidebar-muted-foreground">{text}</p>
}
