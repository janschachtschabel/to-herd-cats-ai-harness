import { Link } from '@tanstack/react-router'
import { useEffect, useRef, useState, type ReactNode, type RefObject } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader } from '@/components/ui/card'
import { viewerZone } from '@/features/automations/zoned'
import type { Locale } from '@/lib/i18n'
import { cn } from '@/lib/utils'
import { AccountStep } from './AccountStep'
import { CodeStep } from './CodeStep'
import { emptyAccount, type Account } from './form'
import { SummaryStep } from './SummaryStep'

const STEPS = ['code', 'account', 'summary'] as const
type Step = (typeof STEPS)[number] | 'closed'

/** The wizard before anyone can sign in (plan Einrichtungsassistent, decision 11):
 *  language and code, organisation and account, a summary. The code and the password
 *  live in this page's state alone; each step takes the focus to its heading. */
export function SetupPage({ onDone }: { onDone: () => void }) {
  const { t, i18n } = useTranslation()
  const [step, setStep] = useState<Step>('code')
  const [code, setCode] = useState('')
  const [account, setAccount] = useState<Account>(() => emptyAccount(viewerZone()))
  const heading = useRef<HTMLHeadingElement>(null)
  const locale: Locale = i18n.language === 'en' ? 'en' : 'de'
  const closed = () => setStep('closed')

  useEffect(() => heading.current?.focus(), [step])

  return (
    <main className="flex min-h-dvh flex-col items-center justify-center gap-6 bg-muted p-4">
      <div className="flex items-center gap-2 text-lg font-semibold tracking-tight">
        <span aria-hidden className="inline-block size-3 rounded-full bg-primary" />
        {t('app.name')}
      </div>
      <Card className="w-full max-w-lg">
        <CardHeader>
          <h1 className="text-xl font-semibold">{t('setup.title')}</h1>
          {step !== 'closed' && <CardDescription>{t('setup.intro')}</CardDescription>}
        </CardHeader>
        <CardContent className="flex flex-col gap-4">
          {step === 'closed' ? (
            <Closed heading={heading} />
          ) : (
            <>
              <StepList current={step} />
              <section aria-labelledby="setup-step" className="flex flex-col gap-4">
                <StepHeading heading={heading}>{t(`setup.steps.${step}`)}</StepHeading>
                {step === 'code' && (
                  <CodeStep
                    code={code}
                    onCode={setCode}
                    onNext={() => setStep('account')}
                    onClosed={closed}
                  />
                )}
                {step === 'account' && (
                  <AccountStep
                    account={account}
                    onAccount={setAccount}
                    onBack={() => setStep('code')}
                    onNext={() => setStep('summary')}
                  />
                )}
                {step === 'summary' && (
                  <SummaryStep
                    code={code}
                    account={account}
                    locale={locale}
                    onBack={() => setStep('account')}
                    onDone={onDone}
                    onClosed={closed}
                  />
                )}
              </section>
            </>
          )}
        </CardContent>
      </Card>
    </main>
  )
}

function StepHeading({
  heading,
  children,
}: {
  heading: RefObject<HTMLHeadingElement | null>
  children: ReactNode
}) {
  return (
    <h2 id="setup-step" ref={heading} tabIndex={-1} className="text-lg font-semibold outline-none">
      {children}
    </h2>
  )
}

/** Where she is: the three steps, the current one marked (text weight and
 *  `aria-current`, never colour alone). */
function StepList({ current }: { current: (typeof STEPS)[number] }) {
  const { t } = useTranslation()
  const at = STEPS.indexOf(current)
  return (
    <ol aria-label={t('setup.stepsLabel')} className="flex flex-wrap gap-x-4 gap-y-1 text-sm">
      {STEPS.map((step, index) => (
        <li
          key={step}
          aria-current={step === current ? 'step' : undefined}
          className={cn(
            'flex items-center gap-1.5',
            step === current ? 'font-semibold text-foreground' : 'text-muted-foreground',
          )}
        >
          <span
            aria-hidden
            className={cn(
              'inline-flex size-5 items-center justify-center rounded-full border text-xs',
              index <= at && 'border-primary',
            )}
          >
            {index + 1}
          </span>
          {t(`setup.steps.${step}`)}
        </li>
      ))}
    </ol>
  )
}

/** Someone else finished first (409) or the wizard closed meanwhile (404). */
function Closed({ heading }: { heading: RefObject<HTMLHeadingElement | null> }) {
  const { t } = useTranslation()
  return (
    <section aria-labelledby="setup-step" className="flex flex-col gap-4">
      <StepHeading heading={heading}>{t('setup.closed.title')}</StepHeading>
      <p className="text-sm">{t('setup.closed.text')}</p>
      <div>
        <Button asChild>
          <Link to="/login">{t('setup.closed.signIn')}</Link>
        </Button>
      </div>
    </section>
  )
}
