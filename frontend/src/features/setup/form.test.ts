import { describe, expect, test } from 'vitest'
import { accountProblems, emptyAccount, PASSWORD_MIN, setupBody } from './form'

const account = {
  org_name: ' Hafenwerk eG ',
  name: ' Olga Ober ',
  email: ' olga@hafenwerk.example ',
  password: 'Hafenkran-Morgenrot-17',
  time_zone: 'Europe/Berlin',
}

describe('the setup form', () => {
  test("the password's length is the API's", () => {
    expect(PASSWORD_MIN).toBe(10)
  })

  test('a whole account has no problem', () => {
    expect(accountProblems(account)).toEqual({})
  })

  test('each missing or wrong field is named', () => {
    const problems = accountProblems({ ...emptyAccount('UTC'), email: 'kein-at', password: 'kurz' })
    expect(Object.keys(problems).sort()).toEqual(['email', 'name', 'org_name', 'password'])
    expect(problems.password).toMatch(/10/)
  })

  test('names of blanks only are problems, as the API refuses them', () => {
    const blanks = { ...account, org_name: '   ', name: '\u00a0\u2003\t' }
    expect(Object.keys(accountProblems(blanks)).sort()).toEqual(['name', 'org_name'])
  })

  test('the body is trimmed, carries the language and no empty zone', () => {
    expect(setupBody(' CODE ', account, 'en')).toEqual({
      code: ' CODE ',
      org_name: 'Hafenwerk eG',
      name: 'Olga Ober',
      email: 'olga@hafenwerk.example',
      password: 'Hafenkran-Morgenrot-17',
      locale: 'en',
      time_zone: 'Europe/Berlin',
    })
    expect(setupBody('c', { ...account, time_zone: '' }, 'de').time_zone).toBeNull()
  })

  test('the empty account starts in the given zone', () => {
    expect(emptyAccount('Europe/Vienna').time_zone).toBe('Europe/Vienna')
  })
})
