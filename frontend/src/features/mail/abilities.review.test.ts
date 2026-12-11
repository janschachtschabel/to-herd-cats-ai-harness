import { describe, expect, it } from 'vitest'
import { mailAbilities } from './abilities'

/** Review M11 task 16, R16-2: `mail.read` is an editor's right on the server
 *  (`core/permissions.py`: `Action.MAIL_READ: SpaceRole.EDITOR`, plan decision 4: a team
 *  mailbox holds outside mail with personal data, and open spaces make everyone a
 *  viewer). The UI's `read` must mirror it. */
describe('mailAbilities', () => {
  it('gives a viewer no reading of the team mailbox, as the server does', () => {
    expect(mailAbilities(null, 'viewer').read).toBe(false)
    expect(mailAbilities(null, 'editor').read).toBe(true)
  })
})
