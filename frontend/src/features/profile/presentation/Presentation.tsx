import { Link } from '@tanstack/react-router'
import { ImageUp, Pencil, Trash2 } from 'lucide-react'
import { useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { useMe } from '@/features/auth/queries'
import { PersonAvatar } from '@/features/people/PersonAvatar'
import { SaveError } from '@/features/shared/forms'
import { NotAPicture } from './picture'
import { PresentationDialog } from './PresentationDialog'
import { useChangePicture } from './queries'

/** „Dein Profil“: how one presents oneself to the team, with the ways to change it. */
export function Presentation() {
  const { t } = useTranslation()
  const me = useMe()
  const [editing, setEditing] = useState(false)
  const picture = useChangePicture()
  const input = useRef<HTMLInputElement>(null)
  const choose = useRef<HTMLButtonElement>(null)
  if (!me) return null
  const { user } = me
  return (
    <section aria-labelledby="presentation-heading" className="mb-8 rounded-lg border p-4">
      <h2 id="presentation-heading" className="text-base font-semibold">
        {t('people.own.title')}
      </h2>
      <p className="mt-1 text-sm text-muted-foreground">
        {t('people.own.whoSees')}{' '}
        <Link
          to="/team/$personId"
          params={{ personId: user.id }}
          className="font-medium text-primary underline-offset-4 hover:underline"
        >
          {t('people.own.view')}
        </Link>
      </p>
      <div className="mt-4 flex flex-wrap items-start gap-4">
        <PersonAvatar person={user} className="size-20 text-2xl" />
        <div className="min-w-0 flex-1 basis-60">
          <p className="font-medium wrap-anywhere">{user.name}</p>
          <p className="text-sm text-muted-foreground wrap-anywhere">
            {user.position || t('people.own.noPosition')}
          </p>
          <p className="mt-2 text-sm whitespace-pre-line wrap-anywhere">
            {user.introduction || (
              <span className="text-muted-foreground">{t('people.own.noIntroduction')}</span>
            )}
          </p>
        </div>
      </div>
      <div className="mt-4 flex flex-wrap gap-2">
        {/* A picture on its way raises the version the form would save at. */}
        <Button size="sm" disabled={picture.isPending} onClick={() => setEditing(true)}>
          <Pencil aria-hidden />
          {t('people.edit')}
        </Button>
        <input
          ref={input}
          type="file"
          accept="image/*"
          className="sr-only"
          tabIndex={-1}
          aria-label={t('people.own.choosePicture')}
          onChange={(event) => {
            const file = event.target.files?.[0]
            if (file) picture.mutate({ file, version: user.version })
            event.target.value = ''
          }}
        />
        <Button
          ref={choose}
          size="sm"
          variant="outline"
          disabled={picture.isPending}
          onClick={() => input.current?.click()}
        >
          <ImageUp aria-hidden />
          {user.photo_tag ? t('people.own.changePicture') : t('people.own.choosePicture')}
        </Button>
        {user.photo_tag && (
          <Button
            size="sm"
            variant="ghost"
            disabled={picture.isPending}
            onClick={() => {
              choose.current?.focus() // this button goes with the picture
              picture.mutate({ file: null, version: user.version })
            }}
          >
            <Trash2 aria-hidden />
            {t('people.own.removePicture')}
          </Button>
        )}
      </div>
      <div role="status" className="text-sm not-empty:mt-3">
        {picture.isPending
          ? t('people.own.pictureSaving')
          : picture.isSuccess &&
            t(picture.data.user.photo_tag ? 'people.own.pictureSet' : 'people.own.pictureGone')}
      </div>
      <div className="mt-3 empty:hidden">
        {picture.error instanceof NotAPicture ? (
          <Alert variant="destructive">
            <AlertDescription>{t('people.own.notAPicture')}</AlertDescription>
          </Alert>
        ) : (
          <SaveError error={picture.error} />
        )}
      </div>
      <PresentationDialog user={user} open={editing} onOpenChange={setEditing} />
    </section>
  )
}
