import { act } from '@testing-library/react'
import { useEffect, useState, type ReactElement } from 'react'
import { apiError, type Call } from './api'

export const noop = () => undefined

let refetched: (row: never) => void = noop

/** A form as its page holds it: the row comes from a query and may change under it
 *  (`arrives`). `useList` mounts the list the row is one of. */
export function Live<R>({
  first,
  form,
  useList = noop,
}: {
  first: R
  form: (row: R) => ReactElement
  useList?: () => unknown
}) {
  useList()
  const [row, setRow] = useState(first)
  useEffect(() => {
    refetched = setRow
  }, [])
  return form(row)
}

/** A refetch in the background brings `row`. */
export const arrives = <R,>(row: R) => act(() => refetched(row as never))

/** Answers as the server does: 409 unless the body names `version`. */
export const guarded = (version: number, answer: object) => (call: Call) =>
  (call.body as { version: number }).version === version
    ? answer
    : apiError(409, 'x.version_conflict')

export const versions = (calls: Call[]) => calls.map((c) => (c.body as { version: number }).version)
