import { Link } from '@tanstack/react-router'
import { Download, MoreHorizontal, RefreshCw, Trash2, Upload } from 'lucide-react'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { ConnectDialog } from '../obsidian/connect/ConnectDialog'
import { useWiki } from '../WikiContext'
import { ImportDialog } from './ImportDialog'
import { okfExportUrl, spaceExportUrl, vaultExportUrl } from './queries'

/** What one seldom needs of a space: export it as a ZIP of Markdown, for Obsidian or in the
 *  Open Knowledge Format (everyone who reads it); import (space.manage); a vault connected to it (`obsidian.connect`); its trash (page.moderate). */
export function SpaceMenu() {
  const { t } = useTranslation()
  const { space, abilities, me } = useWiki()
  const [importing, setImporting] = useState(false)
  const [connecting, setConnecting] = useState(false)
  const connects = me?.permissions.includes('obsidian.connect') ?? false
  return (
    <>
      <DropdownMenu>
        <DropdownMenuTrigger asChild>
          <Button variant="outline" size="icon" aria-label={t('wiki.space.actions')}>
            <MoreHorizontal aria-hidden />
          </Button>
        </DropdownMenuTrigger>
        <DropdownMenuContent align="end">
          <DropdownMenuItem asChild>
            <a href={spaceExportUrl(space.id)} download>
              <Download aria-hidden />
              {t('wiki.transfer.export')}
            </a>
          </DropdownMenuItem>
          <DropdownMenuItem asChild>
            <a href={vaultExportUrl(space.id)} download>
              <Download aria-hidden />
              {t('wiki.transfer.exportObsidian')}
            </a>
          </DropdownMenuItem>
          <DropdownMenuItem asChild>
            <a href={okfExportUrl(space.id)} download>
              <Download aria-hidden />
              {t('wiki.transfer.exportOkf')}
            </a>
          </DropdownMenuItem>
          {connects && (
            <DropdownMenuItem onSelect={() => setConnecting(true)}>
              <RefreshCw aria-hidden />
              {t('wiki.obsidian.menu')}
            </DropdownMenuItem>
          )}
          {abilities.manage && (
            <DropdownMenuItem onSelect={() => setImporting(true)}>
              <Upload aria-hidden />
              {t('wiki.transfer.import')}
            </DropdownMenuItem>
          )}
          {abilities.trash && (
            <>
              <DropdownMenuSeparator />
              <DropdownMenuItem asChild>
                <Link to="/spaces/$spaceId/trash" params={{ spaceId: space.id }}>
                  <Trash2 aria-hidden />
                  {t('wiki.trash.open')}
                </Link>
              </DropdownMenuItem>
            </>
          )}
        </DropdownMenuContent>
      </DropdownMenu>
      {connects && <ConnectDialog open={connecting} onOpenChange={setConnecting} />}
      {abilities.manage && <ImportDialog open={importing} onOpenChange={setImporting} />}
    </>
  )
}
