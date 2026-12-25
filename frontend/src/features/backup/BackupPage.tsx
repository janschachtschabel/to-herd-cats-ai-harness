import { DatabaseBackup, FolderDown } from 'lucide-react'
import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import type { Outcome } from '@/features/drive/accounts/outcome'
import { SaveError } from '@/features/shared/forms'
import {
  EmptyState,
  ErrorState,
  LoadingState,
  LoadMore,
  PageHeader,
} from '@/features/shared/states'
import { ArchivesSection } from './ArchivesSection'
import { BackupPlan } from './BackupPlan'
import { CheckView } from './CheckView'
import { DriveSection } from './drive/DriveSection'
import { DemoSection } from './demo/DemoSection'
import { useBackupRuns, useCheckArchive, useStartBackup } from './queries'
import { ReplaceDialog } from './ReplaceDialog'
import { RestoreNotice } from './RestoreNotice'
import { RunsTable } from './RunsTable'

/** Backups of the whole installation (plan M9 task 13, `backup.manage`: owners only):
 *  the backups with "Jetzt sichern", the archives with download, upload and check, and
 *  restoring an archive in place of everything; the copies in Google Drive and the demo
 *  data below the archives. The lists follow `backup.changed`. `status`: how Google's
 *  consent ended, kept on the page and taken out of the address once shown. */
export function BackupPage({
  status,
  onStatusShown,
}: {
  status?: Outcome | undefined
  onStatusShown?: () => void
}) {
  const { t } = useTranslation()
  const [outcome] = useState(status)
  useEffect(() => {
    if (status) onStatusShown?.()
  }, [status, onStatusShown])
  const runs = useBackupRuns()
  const start = useStartBackup()
  const check = useCheckArchive()
  const [checking, setChecking] = useState<string | null>(null)
  const [replacing, setReplacing] = useState<string | null>(null)
  const [started, setStarted] = useState(false)

  const onCheck = (name: string) => {
    setChecking(name)
    check.mutate(name)
  }

  return (
    <div>
      <PageHeader
        title={t('backup.title')}
        description={t('backup.description')}
        actions={
          <Button disabled={start.isPending} onClick={() => start.mutate()}>
            <DatabaseBackup aria-hidden />
            {start.isPending ? t('backup.starting') : t('backup.start')}
          </Button>
        }
      />
      <p className="-mt-2 mb-4 text-xs text-muted-foreground">{t('backup.workerHint')}</p>
      <BackupPlan />
      <RestoreNotice started={started} />
      {start.isError && <SaveError error={start.error} />}

      <section aria-labelledby="backup-runs">
        <h2 id="backup-runs" className="mb-3 text-lg font-semibold">
          {t('backup.runs.title')}
        </h2>
        {runs.isPending ? (
          <LoadingState rows={3} />
        ) : runs.isError ? (
          <ErrorState error={runs.error} onRetry={() => void runs.refetch()} />
        ) : runs.items.length === 0 ? (
          <EmptyState text={t('backup.runs.empty')} />
        ) : (
          <RunsTable runs={runs.items} />
        )}
        <LoadMore
          hasMore={runs.hasMore}
          loading={runs.loadingMore}
          error={runs.moreError}
          onLoad={runs.loadMore}
        />
      </section>

      <ArchivesSection checking={checking} onCheck={onCheck} />
      {checking && check.isPending && (
        <p className="mt-6 text-sm text-muted-foreground" role="status">
          {t('backup.check.checking')}
        </p>
      )}
      {check.isError && <ErrorState error={check.error} />}
      {check.data && !check.isPending && (
        <CheckView check={check.data} onReplace={() => setReplacing(check.data.archive_name)} />
      )}

      <DriveSection outcome={outcome} />

      <DemoSection onReplace={setReplacing} />

      <aside className="mt-10 flex gap-3 rounded-lg border bg-muted/40 p-4 text-sm">
        <FolderDown className="mt-0.5 size-4 shrink-0 text-muted-foreground" aria-hidden />
        <div>
          <h2 className="font-medium">{t('backup.export.title')}</h2>
          <p className="text-muted-foreground">{t('backup.export.text')}</p>
        </div>
      </aside>

      <ReplaceDialog
        archive={replacing}
        onOpenChange={(open) => !open && setReplacing(null)}
        onStarted={() => setStarted(true)}
      />
    </div>
  )
}
