import { useTranslation } from 'react-i18next'

/** The tools that make a Word or an Excel file. */
export const MAKES_FILES = ['create_document', 'create_spreadsheet']

type Named = Record<string, unknown>

const isNamed = (value: unknown): value is Named => typeof value === 'object' && value !== null
const listOf = (value: unknown): unknown[] => (Array.isArray(value) ? value : [])

/** A file a call wants to make, in words: its name where one was chosen, and of a
 *  spreadsheet each sheet with its columns and how many rows. Everything stands in full
 *  below (`ApprovalSubject`). */
export function FileWords({ args }: { args: Named }) {
  const { t } = useTranslation()
  const sheets = listOf(args.sheets).filter(isNamed)
  return (
    <>
      {typeof args.file_name === 'string' && (
        <li>{t('approvals.card.words.file', { value: args.file_name })}</li>
      )}
      {sheets.map((sheet, index) => {
        const columns = listOf(sheet.columns)
          .filter(isNamed)
          .map((column) => String(column.title ?? ''))
          .join(', ')
        return (
          <li key={index}>
            {t('approvals.card.words.sheet', { name: String(sheet.name ?? ''), columns })} (
            {t('approvals.card.words.rows', { count: listOf(sheet.rows).length })})
          </li>
        )
      })}
    </>
  )
}
