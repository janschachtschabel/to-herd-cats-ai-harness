import { describe, expect, test } from 'vitest'
import { makeAccount } from '@/test/calendarSync'
import { accountTitles } from './state'

const google = (id: string, app: string) =>
  makeAccount({ id, provider: 'google', origins: ['https://www.googleapis.com'], app_name: app })

describe('telling accounts apart (R17-10)', () => {
  test('one Google account is „Google“, CalDAV ones by their host', () => {
    const titles = accountTitles([google('g', 'Google'), makeAccount({ id: 'c' })])
    expect([...titles.values()]).toEqual(['Google', 'CalDAV · dav.example.com'])
  })

  test('Google accounts through different apps are named by their app', () => {
    const titles = accountTitles([google('a', 'Firma'), google('b', 'Privat')])
    expect([...titles.values()]).toEqual(['Google · Firma', 'Google · Privat'])
  })

  test('Google accounts through one app are counted', () => {
    const titles = accountTitles([google('a', 'Firma'), google('b', 'Firma'), google('c', 'X')])
    expect([...titles.values()]).toEqual(['Google', 'Google 2', 'Google 3'])
  })
})
