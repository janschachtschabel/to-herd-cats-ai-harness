import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Alert, AlertDescription } from '@/components/ui/alert'
import type { Outcome } from '@/features/drive/accounts/outcome'
import { HelpLink } from '@/features/shared/help/HelpLink'
import { ErrorState, LoadingState } from '@/features/shared/states'
import { codeText } from '@/lib/errors'
import { AppPart } from './AppPart'
import { ConnectionPart } from './ConnectionPart'
import { CopiesPart } from './CopiesPart'
import { KeyPart } from './KeyPart'
import { StatePart } from './StatePart'
import { useBackupDrive, type Copying } from './queries'

/** Copies of the backups in Google Drive, encrypted before they leave: the Google app,
 *  the connection, what was copied last, the recovery key and fetching a copy back.
 *  `outcome`: how Google's consent ended, back from there. */
export function DriveSection({ outcome }: { outcome?: Outcome | undefined }) {
  const { t } = useTranslation()
  const drive = useBackupDrive()
  const data = drive.data
  const copying = data?.copying ?? null
  const fetched = useFetched(copying)
  const active = copying !== null && copying.connected && copying.state === 'active'
  return (
    <section aria-labelledby="backup-drive" className="mt-10">
      <h2 id="backup-drive" tabIndex={-1} className="text-lg font-semibold outline-none">
        {t('backup.drive.title')}
      </h2>
      <p className="mb-3 max-w-4xl text-sm text-muted-foreground">
        {t('backup.drive.description')}{' '}
        <HelpLink doc="backup" anchor="backupDrive">
          {t('backup.drive.more')}
        </HelpLink>
      </p>
      {outcome && (
        <Alert className="mb-3" variant={outcome === 'connected' ? 'default' : 'destructive'}>
          <AlertDescription>
            <p role="status">{t(`backup.drive.consent.${outcome}`)}</p>
          </AlertDescription>
        </Alert>
      )}
      {drive.isPending ? (
        <LoadingState rows={2} />
      ) : !data ? (
        <ErrorState error={drive.error} onRetry={() => void drive.refetch()} />
      ) : (
        <div className="flex flex-col gap-4 rounded-lg border p-4">
          {data.problem && (
            <Alert variant="destructive">
              <AlertDescription>{codeText(t, data.problem)}</AlertDescription>
            </Alert>
          )}
          {copying && <KeyPart copying={copying} />}
          {copying?.connected && <StatePart copying={copying} fetched={fetched} />}
          <ConnectionPart app={data.app} copying={copying} problem={data.problem !== null} />
          {active && <CopiesPart copying={copying} />}
          <AppPart app={data.app} connected={copying?.connected ?? false} />
        </div>
      )}
    </section>
  )
}

/** The name of a copy whose fetch ended well while this page was open: the server keeps
 *  only what failed, and the archive then stands in the list above. */
function useFetched(copying: Copying | null): string | null {
  const running = copying?.fetch_name ?? null
  const [seen, setSeen] = useState<{ running: string | null; done: string | null }>({
    running,
    done: null,
  })
  if (seen.running !== running) {
    const well = copying?.connected && copying.state === 'active' && !copying.fetch_code
    setSeen({ running, done: running === null && well ? seen.running : null })
  }
  return seen.done
}
