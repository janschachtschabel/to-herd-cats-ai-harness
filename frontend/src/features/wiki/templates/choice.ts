import type { Schemas } from '@/lib/api'

/** Templates every installation brings; their names and texts are the interface's. */
export const BUILT_IN = ['meeting', 'decision', 'howto', 'project'] as const
export type BuiltIn = (typeof BUILT_IN)[number]

const isBuiltIn = (choice: string): choice is BuiltIn =>
  (BUILT_IN as readonly string[]).includes(choice)

/** What a new page starts with. `choice`: '' for an empty page, one that is built in, or a
 *  page of the space. */
export function startOf(
  choice: string,
  textOf: (builtIn: BuiltIn) => string,
): Pick<Schemas['PageCreate'], 'content_md' | 'template_id'> {
  if (!choice) return {}
  return isBuiltIn(choice) ? { content_md: textOf(choice) } : { template_id: choice }
}
