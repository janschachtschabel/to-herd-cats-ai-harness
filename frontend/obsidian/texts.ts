import { getLanguage } from 'obsidian'
import type { Report, Side } from './model'

const de = {
  word: 'Konflikt' as 'Konflikt' | 'conflict',
  command: 'Jetzt abgleichen',
  running: 'Abgleich läuft …',
  done: 'Abgeglichen',
  notConnected: 'Noch kein Bereich verbunden. Das geht in den Einstellungen des Plugins.',
  connected: 'Verbundene Bereiche',
  intro:
    'Ein Ordner dieses Vaults und ein Bereich der App bleiben in beide Richtungen gleich. Den Schlüssel legst du in der App im Bereich unter „Import/Export“ mit „Mit Obsidian verbinden …“ an.',
  add: 'Bereich verbinden',
  address: 'Adresse der App',
  addressHint: 'Zum Beispiel https://wissen.example.org',
  key: 'Schlüssel',
  keyHint: 'Er beginnt mit herd_obs_ und bleibt auf diesem Gerät.',
  folder: 'Ordner in diesem Vault',
  folderHint:
    'Leer: ein Ordner mit dem Namen des Bereichs. Alles in diesem Ordner sieht, wer den Bereich sieht.',
  connect: 'Verbinden',
  disconnect: 'Trennen',
  disconnectHint: 'Notizen bleiben auf beiden Seiten. Den Schlüssel beendest du in der App.',
  syncNow: 'Jetzt abgleichen',
  insecure:
    'Die Adresse beginnt nicht mit https: Schlüssel und Notizen gehen offen durch das Netz.',
  badAddress: 'Das ist keine Adresse einer App.',
  badFolder: 'Bitte einen Ordner angeben, nicht den ganzen Vault und keinen versteckten.',
  folderTaken: 'Dieser Ordner gehört schon zu einem anderen verbundenen Bereich.',
  readOnlySpace: 'Du darfst diesen Bereich nur lesen: Änderungen hier bleiben in deinem Vault.',
  delete: 'Löschen',
  restore: 'Wiederherstellen',
  later: 'Später entscheiden',
  manyTitle: 'Viele Löschungen',
  many: (side: Side, count: number, of: number) =>
    side === 'there'
      ? `${count} von ${of} Dateien fehlen in diesem Vault. Sollen sie auch in der App gelöscht werden?`
      : `${count} von ${of} Dateien gibt es in der App nicht mehr. Sollen sie auch hier in den Papierkorb?`,
  waiting:
    'Wartet auf deine Entscheidung zu vielen Löschungen. „Jetzt abgleichen“ fragt noch einmal.',
  conflicts: (paths: string[]) =>
    `Hier und in der App geändert. Deine Fassung liegt daneben: ${paths.join(', ')}`,
  refused: (n: number) => (n === 1 ? '1 Datei bleibt nur hier' : `${n} Dateien bleiben nur hier`),
  failed: (paths: string[]) =>
    `Dieses Gerät kann nicht ändern oder anlegen: ${paths.join(', ')}. Der nächste Lauf versucht es wieder.`,
  readOnly: (n: number) =>
    n === 1
      ? '1 Änderung bleibt nur hier (nur lesen)'
      : `${n} Änderungen bleiben nur hier (nur lesen)`,
  summary: (r: Report) =>
    [
      r.uploaded && `${r.uploaded} gesendet`,
      r.downloaded && `${r.downloaded} geholt`,
      r.moved && `${r.moved} verschoben`,
      r.deleted && `${r.deleted} gelöscht`,
    ]
      .filter(Boolean)
      .join(', ') || 'nichts Neues',
  errors: {
    offline: 'Die App ist gerade nicht erreichbar.',
    not_the_app: 'Unter dieser Adresse antwortet nicht die App.',
    unsettled: 'Im Bereich wird gerade viel geändert. Der nächste Lauf versucht es wieder.',
    'obsidian.key_invalid': 'Der Schlüssel gilt nicht (mehr). Lege in der App einen neuen an.',
    'obsidian.space_closed': 'Du gehörst nicht mehr zu diesem Bereich.',
    'obsidian.limited': 'Zu viele Anfragen. Der nächste Lauf macht weiter.',
    'maintenance.active': 'Die App wird gerade gewartet.',
    'attachment.too_large': 'zu groß',
    'attachment.type_not_allowed': 'Diese Dateiart nimmt die App nicht an',
    'attachment.type_mismatch': 'Inhalt und Endung passen nicht zusammen',
    'attachment.rejected_by_scan': 'von der Virenprüfung abgelehnt',
    'vault.note_too_large': 'Notiz zu lang',
    'vault.note_invalid': 'Die Notiz enthält unlesbare Zeichen',
    'vault.path_invalid': 'Diesen Namen nimmt die App nicht an',
    'vault.path_taken': 'In der App trägt schon etwas anderes diesen Namen',
    'auth.permission_denied': 'Das erlaubt deine Rolle in diesem Bereich nicht',
  } as Record<string, string>,
  error: (code: string) => `Der Abgleich ist fehlgeschlagen (${code}).`,
}

const en: typeof de = {
  word: 'conflict',
  command: 'Sync now',
  running: 'Syncing …',
  done: 'In step',
  notConnected: 'No space connected yet. Do that in the plugin’s settings.',
  connected: 'Connected spaces',
  intro:
    'A folder of this vault and a space of the app stay in step, both ways. Make the key in the app, in the space under “Import/Export” with “Connect with Obsidian …”.',
  add: 'Connect a space',
  address: 'Address of the app',
  addressHint: 'For example https://wissen.example.org',
  key: 'Key',
  keyHint: 'It begins with herd_obs_ and stays on this device.',
  folder: 'Folder in this vault',
  folderHint:
    'Empty: a folder with the space’s name. Whoever sees the space sees everything in this folder.',
  connect: 'Connect',
  disconnect: 'Disconnect',
  disconnectHint: 'Notes stay on both sides. End the key in the app.',
  syncNow: 'Sync now',
  insecure:
    'The address does not begin with https: key and notes travel openly through the network.',
  badAddress: 'That is no address of an app.',
  badFolder: 'Please name a folder, not the whole vault and no hidden one.',
  folderTaken: 'This folder already belongs to another connected space.',
  readOnlySpace: 'You may only read this space: changes made here stay in your vault.',
  delete: 'Delete',
  restore: 'Restore',
  later: 'Decide later',
  manyTitle: 'Many deletions',
  many: (side, count, of) =>
    side === 'there'
      ? `${count} of ${of} files are missing in this vault. Delete them in the app too?`
      : `${count} of ${of} files are gone from the app. Move them to the trash here too?`,
  waiting: 'Waiting for your decision about many deletions. “Sync now” asks again.',
  conflicts: (paths) =>
    `Changed here and in the app. Your version lies beside it: ${paths.join(', ')}`,
  refused: (n) => (n === 1 ? '1 file stays here only' : `${n} files stay here only`),
  failed: (paths) =>
    `This device cannot change or create: ${paths.join(', ')}. The next run tries again.`,
  readOnly: (n) =>
    n === 1 ? '1 change stays here only (read only)' : `${n} changes stay here only (read only)`,
  summary: (r) =>
    [
      r.uploaded && `${r.uploaded} sent`,
      r.downloaded && `${r.downloaded} fetched`,
      r.moved && `${r.moved} moved`,
      r.deleted && `${r.deleted} deleted`,
    ]
      .filter(Boolean)
      .join(', ') || 'nothing new',
  errors: {
    offline: 'The app cannot be reached right now.',
    not_the_app: 'It is not the app that answers at this address.',
    unsettled: 'The space is changing a lot right now. The next run tries again.',
    'obsidian.key_invalid': 'The key is not valid (any more). Make a new one in the app.',
    'obsidian.space_closed': 'You no longer belong to this space.',
    'obsidian.limited': 'Too many requests. The next run goes on.',
    'maintenance.active': 'The app is under maintenance right now.',
    'attachment.too_large': 'too large',
    'attachment.type_not_allowed': 'the app does not take this type of file',
    'attachment.type_mismatch': 'content and extension do not match',
    'attachment.rejected_by_scan': 'refused by the virus scan',
    'vault.note_too_large': 'note too long',
    'vault.note_invalid': 'the note holds unreadable characters',
    'vault.path_invalid': 'the app does not take this name',
    'vault.path_taken': 'something else in the app has this name',
    'auth.permission_denied': 'your role in this space does not allow it',
  },
  error: (code) => `The sync failed (${code}).`,
}

export type Texts = typeof de

export const texts = (): Texts => (getLanguage().startsWith('de') ? de : en)

export const wordError = (t: Texts, code: string): string => t.errors[code] ?? t.error(code)
