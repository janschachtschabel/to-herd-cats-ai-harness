import type { ImapIn, MailboxChange } from '../mutations'
import type { Mailbox } from '../queries'

export type Security = 'tls' | 'starttls'

/** The security a well-known mail port speaks (993 and 465 TLS from the start, 143 and
 *  587 STARTTLS); another port keeps what was chosen. */
export function securityForPort(port: string, current: Security): Security {
  if (port === '993' || port === '465') return 'tls'
  if (port === '143' || port === '587') return 'starttls'
  return current
}

/** The form as typed: ports as text, the password empty unless typed. */
export interface ImapValues {
  address: string
  label: string
  username: string
  password: string
  imapHost: string
  imapPort: string
  imapSecurity: Security
  smtpHost: string
  smtpPort: string
  smtpSecurity: Security
  fileSent: boolean
}

export function emptyValues(): ImapValues {
  return {
    address: '',
    label: '',
    username: '',
    password: '',
    imapHost: '',
    imapPort: '993',
    imapSecurity: 'tls',
    smtpHost: '',
    smtpPort: '465',
    smtpSecurity: 'tls',
    fileSent: true,
  }
}

const security = (value: string | null): Security => (value === 'starttls' ? 'starttls' : 'tls')

/** A stored mailbox in the form: never its password (the field starts empty). */
export function valuesOf(mailbox: Mailbox): ImapValues {
  return {
    address: mailbox.address ?? '',
    label: mailbox.label ?? '',
    username: mailbox.username ?? '',
    password: '',
    imapHost: mailbox.imap_host ?? '',
    imapPort: String(mailbox.imap_port ?? ''),
    imapSecurity: security(mailbox.imap_security),
    smtpHost: mailbox.smtp_host ?? '',
    smtpPort: String(mailbox.smtp_port ?? ''),
    smtpSecurity: security(mailbox.smtp_security),
    fileSent: mailbox.file_sent,
  }
}

/** The fields that must be filled (the password only when connecting, or when the
 *  route changes: `routeChanged`). */
export function missing(values: ImapValues, { creating }: { creating: boolean }): string[] {
  const needed: (keyof ImapValues)[] = ['imapHost', 'imapPort', 'smtpHost', 'smtpPort']
  if (creating) needed.push('address', 'password')
  return needed.filter((key) => String(values[key]).trim() === '')
}

const port = (value: string) => Number.parseInt(value.trim(), 10)
const orNull = (value: string) => value.trim() || null

export function createBody(values: ImapValues): ImapIn {
  return {
    address: values.address.trim(),
    label: orNull(values.label),
    username: orNull(values.username),
    password: values.password,
    imap_host: values.imapHost.trim(),
    imap_port: port(values.imapPort),
    imap_security: values.imapSecurity,
    smtp_host: values.smtpHost.trim(),
    smtp_port: port(values.smtpPort),
    smtp_security: values.smtpSecurity,
    file_sent: values.fileSent,
  }
}

/** What changed against the mailbox as opened; the password only when typed. */
export function changeBody(opened: Mailbox, values: ImapValues): MailboxChange {
  const was = valuesOf(opened)
  const body: MailboxChange = {}
  if (values.label.trim() !== was.label) body.label = orNull(values.label)
  if (values.fileSent !== was.fileSent) body.file_sent = values.fileSent
  if (values.username.trim() !== was.username) body.username = orNull(values.username)
  if (values.imapHost.trim() !== was.imapHost) body.imap_host = values.imapHost.trim()
  if (values.imapPort.trim() !== was.imapPort) body.imap_port = port(values.imapPort)
  if (values.imapSecurity !== was.imapSecurity) body.imap_security = values.imapSecurity
  if (values.smtpHost.trim() !== was.smtpHost) body.smtp_host = values.smtpHost.trim()
  if (values.smtpPort.trim() !== was.smtpPort) body.smtp_port = port(values.smtpPort)
  if (values.smtpSecurity !== was.smtpSecurity) body.smtp_security = values.smtpSecurity
  if (!values.password) return body
  // A password typed here goes with the servers the form shows, never to one set
  // elsewhere meanwhile.
  const { username, imap_host, imap_port, imap_security, smtp_host, smtp_port, smtp_security } =
    createBody(values)
  const route = { imap_host, imap_port, imap_security, smtp_host, smtp_port, smtp_security }
  return { ...body, ...route, username, password: values.password }
}

const ROUTE: (keyof MailboxChange)[] = [
  'imap_host',
  'imap_port',
  'imap_security',
  'smtp_host',
  'smtp_port',
  'smtp_security',
]

/** A new server, port or security: the server asks for the password again (422
 *  `mailbox.secret_required`), so the form says so before sending. A new user name is
 *  checked with the stored password. */
export function routeChanged(body: MailboxChange): boolean {
  return ROUTE.some((key) => key in body)
}
