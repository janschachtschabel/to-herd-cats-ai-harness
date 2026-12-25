import { expect, test } from 'vitest'
import { makeSpace } from '@/test/api'
import { spacesByTeam } from './teams'

const IT = { id: 'it', name: 'IT' }
const MARKETING = { id: 'ma', name: 'Marketing' }

test('teams by name with their spaces in the order given, those of no team last', () => {
  const spaces = [
    makeSpace({ name: 'Allgemein' }),
    makeSpace({ name: 'Kampagnen', team: MARKETING }),
    makeSpace({ name: 'Betrieb', team: IT }),
    makeSpace({ name: 'Anleitungen', team: IT }),
  ]
  expect(
    spacesByTeam(spaces).map((group) => [group.team?.name, group.spaces.map((s) => s.name)]),
  ).toEqual([
    ['IT', ['Betrieb', 'Anleitungen']],
    ['Marketing', ['Kampagnen']],
    [undefined, ['Allgemein']],
  ])
})

test('two teams of one name stay apart; no group without spaces', () => {
  const spaces = [
    makeSpace({ team: { id: 'a', name: 'IT' } }),
    makeSpace({ team: { id: 'b', name: 'IT' } }),
  ]
  expect(spacesByTeam(spaces)).toHaveLength(2)
  expect(spacesByTeam([])).toEqual([])
})
