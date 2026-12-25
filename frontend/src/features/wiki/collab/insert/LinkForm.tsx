import type { Editor } from '@tiptap/react'
import { useMemo, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { NativeSelect } from '@/components/ui/native-select'
import { Field, FormActions } from '@/features/shared/forms'
import { PageOptions } from '../../PageParentSelect'
import { buildTree, flattenTree } from '../../tree'
import { useWiki } from '../../WikiContext'
import { webAddress } from './address'
import {
  currentLink,
  insertText,
  pageAddress,
  pageOfAddress,
  setLink,
  wikiLink,
} from './linkCommands'

type Target = 'web' | 'page'

/** Where the link leads (a web or e-mail address, or a page picked from the space's
 *  tree) and, where no text is selected, what it says. */
export function LinkForm({
  editor,
  readOnly,
  onDone,
  onCancel,
}: {
  editor: Editor
  readOnly: boolean
  onDone: () => void
  onCancel: () => void
}) {
  const { t } = useTranslation()
  const { nodes } = useWiki()
  const options = useMemo(() => flattenTree(buildTree(nodes)), [nodes])
  const [opened] = useState(() => {
    const href = currentLink(editor)
    const id = href === null ? null : pageOfAddress(href)
    const page = nodes.some((node) => node.id === id) ? id : null
    return { href, page, selected: !editor.state.selection.empty }
  })
  const [target, setTarget] = useState<Target>(opened.page ? 'page' : 'web')
  const [address, setAddress] = useState(opened.page ? '' : (opened.href ?? ''))
  const [pageId, setPageId] = useState(opened.page ?? '')
  const [label, setLabel] = useState('')
  const [tried, setTried] = useState(false)
  // What a page brought along (a relative address) is kept while nobody changes it.
  const href = opened.href && address === opened.href ? opened.href : webAddress(address)
  const asksText = opened.href === null && !opened.selected

  function submit() {
    setTried(true)
    if (target === 'web') {
      if (href && setLink(editor, href, label.trim() || address.trim())) onDone()
      return
    }
    const page = nodes.find((node) => node.id === pageId)
    if (!page) return
    const asTitle = asksText && !label.trim() ? wikiLink(page, nodes) : null
    const inserted = asTitle
      ? insertText(editor, asTitle)
      : setLink(editor, pageAddress(page.id), label.trim() || page.title)
    if (inserted) onDone()
  }

  return (
    <form
      noValidate
      className="flex flex-col gap-3"
      onSubmit={(event) => {
        event.preventDefault()
        submit()
      }}
    >
      {opened.href === null && opened.selected && (
        <p className="text-sm">{t('wiki.live.insert.link.selection')}</p>
      )}
      <fieldset className="flex flex-col gap-1.5 text-sm">
        <legend className="mb-1.5 font-medium">{t('wiki.live.insert.link.target')}</legend>
        {(['web', 'page'] as const).map((choice) => (
          <label key={choice} className="flex items-center gap-2">
            <input
              type="radio"
              name="link-target"
              className="accent-primary"
              checked={target === choice}
              onChange={() => {
                setTarget(choice)
                setTried(false)
              }}
            />
            {t(`wiki.live.insert.link.${choice}`)}
          </label>
        ))}
      </fieldset>
      {target === 'web' ? (
        <Field
          label={t('wiki.live.insert.link.address')}
          hint={t('wiki.live.insert.link.addressHint')}
          error={tried && !href ? t('wiki.live.insert.link.addressInvalid') : undefined}
        >
          {(props) => (
            <Input
              {...props}
              inputMode="url"
              autoComplete="off"
              value={address}
              onChange={(event) => setAddress(event.target.value)}
            />
          )}
        </Field>
      ) : (
        <Field
          label={t('wiki.live.insert.link.pageLabel')}
          error={tried && !pageId ? t('wiki.live.insert.link.pageMissing') : undefined}
        >
          {(props) => (
            <NativeSelect
              {...props}
              value={pageId}
              onChange={(event) => setPageId(event.target.value)}
            >
              <option value="">{t('wiki.live.insert.link.pageChoose')}</option>
              <PageOptions options={options} />
            </NativeSelect>
          )}
        </Field>
      )}
      {asksText && (
        <Field
          label={t('wiki.live.insert.link.text')}
          hint={t(
            target === 'web'
              ? 'wiki.live.insert.link.textHint'
              : 'wiki.live.insert.link.textHintPage',
          )}
        >
          {(props) => (
            <Input {...props} value={label} onChange={(event) => setLabel(event.target.value)} />
          )}
        </Field>
      )}
      {readOnly && (
        <p role="status" className="text-sm">
          {t('wiki.live.insert.readOnly')}
        </p>
      )}
      <FormActions>
        <Button type="button" variant="outline" onClick={onCancel}>
          {t('actions.cancel')}
        </Button>
        <Button type="submit" disabled={readOnly}>
          {t(opened.href === null ? 'wiki.live.insert.submit' : 'wiki.live.insert.link.save')}
        </Button>
      </FormActions>
    </form>
  )
}
