import type { TFunction } from 'i18next'
import { copyText } from '@/lib/clipboard'
import { notify } from '@/lib/notify'

/** Copies the full address of a place in the app and says so. Where the browser gives no
 *  clipboard, the notice stays and shows the address, to be copied by hand. */
export async function copyLink(t: TFunction, path: string): Promise<void> {
  const link = `${window.location.origin}${path}`
  const ok = await copyText(link)
  notify({
    id: 'copy-link',
    text: ok ? t('copyLink.done') : t('copyLink.failed', { link }),
    tone: ok ? 'done' : 'error',
  })
}
