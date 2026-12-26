import { expect, test } from 'vitest'
import { plainSnippet } from './snippet'

test.each([
  [
    '## ⟦Urlaub⟧ beantragen\n\nBis **Freitag**, *bitte*.',
    '⟦Urlaub⟧ beantragen Bis Freitag, bitte.',
  ],
  ['| Name | **⟦Tage⟧** |\n| --- | :---: |\n| Mia | 30 |', 'Name · ⟦Tage⟧ Mia · 30'],
  ['- [ ] siehe [die ⟦Liste⟧](https://example.com/a)', 'siehe die ⟦Liste⟧'],
  ['[hier](https://⟦example⟧.com)', '[hier](https://⟦example⟧.com)'],
  ['[[Handbuch|das ⟦Buch⟧]] und [[Ablage]]', 'das ⟦Buch⟧ und Ablage'],
  ['> zitiert `code` und ~~alt~~', 'zitiert code und alt'],
  ['2 * 3 * 4, snake_case, a || b || c, #1', '2 * 3 * 4, snake_case, a || b || c, #1'],
  ['fett** und 1\\. Punkt', 'fett und 1. Punkt'],
  ['```bash\nnpm ⟦run⟧\n```', 'npm ⟦run⟧'],
])('%j reads as plain text', (markdown, text) => {
  expect(plainSnippet(markdown)).toBe(text)
})
