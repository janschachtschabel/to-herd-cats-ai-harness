import { KeyRound, LogOut, MoreHorizontal, UserCheck, UserX } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import type { Schemas } from '@/lib/api'

/** What one may do with one person of the list: edit; decide on one awaiting approval;
 *  the rarer steps, each asked about first, in a menu. */
export function UserActions({
  user,
  onEdit,
  onDecide,
  onResetTotp,
  onSignOut,
  onToggle,
}: {
  user: Schemas['AdminUserOut']
  onEdit: () => void
  onDecide: (approve: boolean) => void
  onResetTotp: () => void
  onSignOut: () => void
  onToggle: () => void
}) {
  const { t } = useTranslation()
  const { name } = user
  return (
    <div className="flex justify-end gap-1">
      <Button
        variant="ghost"
        size="sm"
        aria-label={t('users.edit.openNamed', { name })}
        onClick={onEdit}
      >
        {t('actions.edit')}
      </Button>
      {user.awaiting_approval_since ? (
        <>
          <Button
            variant="outline"
            size="sm"
            aria-label={t('users.pending.approve.openNamed', { name })}
            onClick={() => onDecide(true)}
          >
            {t('users.pending.approve.action')}
          </Button>
          <Button
            variant="ghost"
            size="sm"
            aria-label={t('users.pending.reject.openNamed', { name })}
            onClick={() => onDecide(false)}
          >
            {t('users.pending.reject.action')}
          </Button>
        </>
      ) : (
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="ghost" size="icon-sm" aria-label={t('users.more', { name })}>
              <MoreHorizontal aria-hidden />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end">
            {user.totp_enabled && (
              <DropdownMenuItem onSelect={onResetTotp}>
                <KeyRound aria-hidden />
                {t('totp.admin.reset')}
              </DropdownMenuItem>
            )}
            {user.is_active && (
              <DropdownMenuItem onSelect={onSignOut}>
                <LogOut aria-hidden />
                {t('users.signOut.action')}
              </DropdownMenuItem>
            )}
            <DropdownMenuItem
              variant={user.is_active ? 'destructive' : 'default'}
              onSelect={onToggle}
            >
              {user.is_active ? <UserX aria-hidden /> : <UserCheck aria-hidden />}
              {t(user.is_active ? 'users.deactivate.action' : 'users.reactivate.action')}
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      )}
    </div>
  )
}
