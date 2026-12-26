import { Plus } from 'lucide-react'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { ConfirmDialog } from '@/features/shared/ConfirmDialog'
import {
  EmptyState,
  ErrorState,
  LoadingState,
  LoadMore,
  PageHeader,
} from '@/features/shared/states'
import { When } from '@/features/shared/When'
import type { User } from '@/lib/api'
import { notify } from '@/lib/notify'
import { CreateUserDialog } from './CreateUserDialog'
import { EditUserDialog } from './EditUserDialog'
import {
  usePendingCount,
  usePendingUsers,
  useSetUserActive,
  useSignUserOut,
  useUsers,
} from './queries'
import { SignupDecisionDialog, type SignupDecision } from './SignupDecisionDialog'
import { TotpResetDialog } from './TotpResetDialog'
import { UserActions } from './UserActions'
import { UsersViewTabs, type UsersFilter } from './UsersViewTabs'

function StatusBadge({ user }: { user: User }) {
  const { t } = useTranslation()
  if (user.awaiting_approval_since) return <Badge>{t('users.status.pending')}</Badge>
  return (
    <Badge variant={user.is_active ? 'secondary' : 'outline'}>
      {user.is_active ? t('users.status.active') : t('users.status.inactive')}
    </Badge>
  )
}

/** Everyone (`all`) or the self-registered accounts awaiting approval (`pending`). */
export function UsersPage({ filter = 'all' }: { filter?: UsersFilter }) {
  const { t } = useTranslation()
  const everyone = useUsers(filter === 'all')
  const waiting = usePendingUsers(filter === 'pending')
  const users = filter === 'pending' ? waiting : everyone
  const pendingCount = usePendingCount(true)
  const [deciding, setDeciding] = useState<SignupDecision | null>(null)
  const setActive = useSetUserActive()
  const [creating, setCreating] = useState(false)
  const [editing, setEditing] = useState<User | null>(null)
  const [toggling, setToggling] = useState<User | null>(null)
  const signOut = useSignUserOut()
  const [signingOut, setSigningOut] = useState<User | null>(null)
  const [resetting, setResetting] = useState<User | null>(null)

  const confirmToggle = () => {
    if (!toggling) return
    setActive.mutate(
      { userId: toggling.id, active: !toggling.is_active },
      { onSuccess: () => setToggling(null) },
    )
  }

  const confirmSignOut = () => {
    if (!signingOut) return
    signOut.mutate(signingOut.id, {
      onSuccess: () => {
        notify({ text: t('users.signOut.done', { name: signingOut.name }) })
        setSigningOut(null)
      },
    })
  }

  return (
    <div>
      <PageHeader
        title={t('users.title')}
        description={t('users.description')}
        actions={
          <Button onClick={() => setCreating(true)}>
            <Plus aria-hidden />
            {t('users.create.open')}
          </Button>
        }
      />
      <UsersViewTabs filter={filter} pending={pendingCount} />
      {filter === 'pending' && (
        <Alert className="mb-4">
          <AlertDescription>{t('users.pending.hint')}</AlertDescription>
        </Alert>
      )}
      {users.isPending ? (
        <LoadingState />
      ) : users.isError ? (
        <ErrorState error={users.error} onRetry={() => void users.refetch()} />
      ) : users.items.length === 0 ? (
        <EmptyState text={filter === 'pending' ? t('users.pending.empty') : t('users.empty')} />
      ) : (
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>{t('users.fields.name')}</TableHead>
              <TableHead>{t('users.fields.role')}</TableHead>
              <TableHead>{t('users.fields.status')}</TableHead>
              <TableHead>{t('users.fields.lastLogin')}</TableHead>
              <TableHead className="w-0">
                <span className="sr-only">{t('common.actions')}</span>
              </TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {users.items.map((user) => (
              <TableRow key={user.id}>
                <TableCell>
                  <div className="font-medium">{user.name}</div>
                  <div className="text-xs text-muted-foreground">{user.email}</div>
                </TableCell>
                <TableCell>{t(`systemRoles.${user.system_role}`)}</TableCell>
                <TableCell>
                  <div className="flex flex-wrap gap-1">
                    <StatusBadge user={user} />
                    {user.totp_enabled && (
                      <Badge variant="outline" aria-label={t('totp.admin.badgeLabel')}>
                        {t('totp.admin.badge')}
                      </Badge>
                    )}
                  </div>
                </TableCell>
                <TableCell className="text-muted-foreground">
                  {user.last_login_at ? <When at={user.last_login_at} /> : t('users.neverLoggedIn')}
                </TableCell>
                <TableCell>
                  <UserActions
                    user={user}
                    onEdit={() => setEditing(user)}
                    onDecide={(approve) => setDeciding({ user, approve })}
                    onResetTotp={() => setResetting(user)}
                    onSignOut={() => {
                      signOut.reset()
                      setSigningOut(user)
                    }}
                    onToggle={() => {
                      setActive.reset()
                      setToggling(user)
                    }}
                  />
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      )}
      <LoadMore
        hasMore={users.hasMore}
        loading={users.loadingMore}
        error={users.moreError}
        onLoad={users.loadMore}
      />
      <CreateUserDialog open={creating} onOpenChange={setCreating} />
      <EditUserDialog user={editing} onClose={() => setEditing(null)} />
      <SignupDecisionDialog decision={deciding} onClose={() => setDeciding(null)} />
      <TotpResetDialog person={resetting} onClose={() => setResetting(null)} />
      <ConfirmDialog
        open={toggling !== null}
        title={toggling?.is_active ? t('users.deactivate.title') : t('users.reactivate.title')}
        text={t(toggling?.is_active ? 'users.deactivate.text' : 'users.reactivate.text', {
          name: toggling?.name ?? '',
        })}
        confirmLabel={
          toggling?.is_active ? t('users.deactivate.action') : t('users.reactivate.action')
        }
        destructive={toggling?.is_active}
        pending={setActive.isPending}
        error={setActive.error}
        onConfirm={confirmToggle}
        onOpenChange={(open) => !open && setToggling(null)}
      />
      <ConfirmDialog
        open={signingOut !== null}
        title={t('users.signOut.title')}
        text={t('users.signOut.text', { name: signingOut?.name ?? '' })}
        confirmLabel={t('users.signOut.action')}
        destructive
        pending={signOut.isPending}
        error={signOut.error}
        onConfirm={confirmSignOut}
        onOpenChange={(open) => !open && setSigningOut(null)}
      />
    </div>
  )
}
