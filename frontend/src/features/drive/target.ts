/** What a Drive link hangs on (plan M11 decision 7): a page, a ticket (by its number)
 *  or a space itself. `spaceId` is always the target's space (the server says so for
 *  each link too); `key` names it in a query key. */
export type DriveTarget =
  | { kind: 'page'; key: string; spaceId: string }
  | { kind: 'ticket'; key: string; spaceId: string; number: number }
  | { kind: 'space'; key: string; spaceId: string }

export const pageTarget = (pageId: string, spaceId: string): DriveTarget => ({
  kind: 'page',
  key: pageId,
  spaceId,
})

export const ticketTarget = (number: number, spaceId: string): DriveTarget => ({
  kind: 'ticket',
  key: String(number),
  spaceId,
  number,
})

export const spaceTarget = (spaceId: string): DriveTarget => ({
  kind: 'space',
  key: spaceId,
  spaceId,
})
