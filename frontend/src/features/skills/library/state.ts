import type { LibraryEntry, LibraryLanguage } from './queries'

export type Category = LibraryEntry['category']

/** The categories in the order the library shows them. */
export const CATEGORIES: readonly Category[] = [
  'product',
  'support',
  'marketing',
  'sales',
  'data',
  'people',
  'operations',
  'engineering',
  'design',
  'finance',
  'legal',
  'productivity',
]

/** Entries grouped by category in `CATEGORIES` order (empty groups left out), each
 *  group sorted by its title in `language`. */
export function byCategory(
  entries: readonly LibraryEntry[],
  language: string,
): { category: Category; entries: LibraryEntry[] }[] {
  const lang = language.startsWith('en') ? 'en' : 'de'
  return CATEGORIES.map((category) => ({
    category,
    entries: entries
      .filter((e) => e.category === category)
      .sort((a, b) => a.title[lang].localeCompare(b.title[lang], lang)),
  })).filter((group) => group.entries.length > 0)
}

/** An entry only the library has may be adopted; a name the target holds never is. */
export function adoptable(entry: LibraryEntry): boolean {
  return entry.state === 'available'
}

/** The language the instructions are offered in first: the interface's. */
export function languageOf(interfaceLanguage: string): LibraryLanguage {
  return interfaceLanguage.startsWith('en') ? 'en' : 'de'
}

/** The title or summary in the interface's language (German unless English). */
export function textIn(text: { de: string; en: string }, language: string): string {
  return language.startsWith('en') ? text.en : text.de
}
