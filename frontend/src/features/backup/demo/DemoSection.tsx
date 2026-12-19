import { Lock, PackagePlus } from 'lucide-react'
import { useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { SaveError } from '@/features/shared/forms'
import { HelpLink } from '@/features/shared/help/HelpLink'
import { ErrorState } from '@/features/shared/states'
import { DemoLoadDialog } from './DemoLoadDialog'
import { DemoNotice } from './DemoNotice'
import { DemoPeople } from './DemoPeople'
import { DemoProgress } from './DemoProgress'
import { useReloadAfterLoad } from './afterLoad'
import { useDemo, useLockDemoPeople } from './queries'

/** The demo data in the backup page (plan Schlusspaket Task 4): load them, follow the
 *  load, lock the demo people, go back to the state before. Absent where the API
 *  answers 404 (`HERD_DEMO_ENABLED` off). The server judges every press again. */
export function DemoSection({ onReplace }: { onReplace: (archive: string) => void }) {
  const { t } = useTranslation()
  const demo = useDemo()
  const lock = useLockDemoPeople()
  const [open, setOpen] = useState(false)
  const heading = useRef<HTMLHeadingElement>(null)
  /** Set when the dialog closes because a load began (or one already ran): the
   *  button that opened it is gone then, so the focus goes to the heading. */
  const toHeading = useRef(false)
  useReloadAfterLoad(demo.data?.load?.state)

  if (demo.isPending || demo.data === null) return null
  const data = demo.data
  const load = data?.load ?? null
  const running = load?.state === 'running'
  const mayLoad = data !== undefined && !running && data.people.length === 0
  const mayLock = !running && (data?.people.some((person) => person.active) ?? false)

  return (
    <section aria-labelledby="backup-demo" className="mt-10">
      <h2
        id="backup-demo"
        ref={heading}
        tabIndex={-1}
        className="text-lg font-semibold outline-none"
      >
        {t('backup.demo.title')}
      </h2>
      <p className="mb-3 text-sm text-muted-foreground">
        {t('backup.demo.description')}{' '}
        <HelpLink doc="backup" anchor="demoData">
          {t('backup.demo.more')}
        </HelpLink>
      </p>
      {demo.isError ? (
        <ErrorState error={demo.error} onRetry={() => void demo.refetch()} />
      ) : (
        <div className="flex flex-col gap-3">
          {load && running && <DemoProgress load={load} />}
          {load && !running && <DemoNotice load={load} onReplace={onReplace} />}
          {data && data.people.length > 0 && <DemoPeople people={data.people} />}
          <div className="flex flex-wrap gap-2">
            {mayLoad && (
              <Button variant="outline" onClick={() => setOpen(true)}>
                <PackagePlus aria-hidden />
                {t('backup.demo.open')}
              </Button>
            )}
            {mayLock && (
              <Button
                variant="outline"
                disabled={lock.isPending}
                aria-describedby="backup-demo-lock-hint"
                onClick={() => lock.mutate()}
              >
                <Lock aria-hidden />
                {t('backup.demo.lock')}
              </Button>
            )}
          </div>
          {mayLock && (
            <p id="backup-demo-lock-hint" className="text-xs text-muted-foreground">
              {t('backup.demo.lockHint')}
            </p>
          )}
          {lock.isError && <SaveError error={lock.error} />}
        </div>
      )}
      {data && (
        <DemoLoadDialog
          open={open}
          demo={data}
          onOpenChange={setOpen}
          onLeft={() => {
            toHeading.current = true
          }}
          onCloseAutoFocus={(event) => {
            if (!toHeading.current) return
            toHeading.current = false
            event.preventDefault()
            heading.current?.focus()
          }}
        />
      )}
    </section>
  )
}
