import type { Schemas } from '@/lib/api'
import { byPlace, type Item } from './items'
import signs from './signs.json'

export type VoteSymbol = Schemas['VoteSymbol']

/** Every symbol one can vote with, and its sign, in the order they are shown. */
export const VOTES = Object.entries(signs.votes) as [VoteSymbol, string][]
export const STICKERS = signs.stickers
/** Those one reaches for when a team decides; the others wait in a menu. */
export const FIRST = VOTES.slice(0, 3)
export const MORE = VOTES.slice(3)

export const signOf = (symbol: VoteSymbol) => signs.votes[symbol]
export const mayVote = (item: Item) => item.kind !== 'connection'
export const isMine = (item: Item, symbol: VoteSymbol) =>
  item.votes.some((v) => v.symbol === symbol && v.mine)

/** The symbols somebody voted with, the most used first. */
export function usedSymbols(items: Iterable<Item>): VoteSymbol[] {
  const sums = new Map<VoteSymbol, number>()
  for (const { votes } of items)
    for (const { symbol, count } of votes) sums.set(symbol, (sums.get(symbol) ?? 0) + count)
  const order = VOTES.map(([symbol]) => symbol).filter((symbol) => sums.has(symbol))
  return order.sort((a, b) => sums.get(b)! - sums.get(a)!)
}

/** What was voted for with one symbol, the most votes first; equal ones as they lie. */
export function ranking(items: Iterable<Item>, symbol: VoteSymbol) {
  const count = (item: Item) => item.votes.find((v) => v.symbol === symbol)?.count ?? 0
  return [...items]
    .map((item) => ({ item, count: count(item) }))
    .filter((line) => line.count > 0)
    .sort((a, b) => b.count - a.count || byPlace(a.item, b.item))
}
