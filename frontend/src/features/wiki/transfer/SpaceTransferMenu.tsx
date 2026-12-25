import { ArrowDownUp, Download, RefreshCw, Upload } from 'lucide-react'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { ConnectDialog } from '../obsidian/connect/ConnectDialog'
import { useWiki } from '../WikiContext'
import { ImportDialog } from './ImportDialog'
import { spaceExportUrl, vaultExportUrl } from './queries'

/** Export the space as a ZIP of Markdown or for Obsidian (everyone who reads it);
 *  import (space.manage); a vault connected to it (`obsidian.connect`). */
export function SpaceTransferMenu() {
  const { t } = useTranslation()
  const { space, abilities, me } = useWiki()
  const [importing, setImporting] = useState(false)
  const [connecting, setConnecting] = useState(false)
  const connects = me?.permissions.includes('obsidian.connect') ?? false
  return (
    <>
      <DropdownMenu>
        <DropdownMenuTrigger asChild>
          <Button variant="outline">
            <ArrowDownUp aria-hidden />
            {t('wiki.transfer.menu')}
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
        </DropdownMenuContent>
      </DropdownMenu>
      {connects && <ConnectDialog open={connecting} onOpenChange={setConnecting} />}
      {abilities.manage && <ImportDialog open={importing} onOpenChange={setImporting} />}
    </>
  )
}
