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
  ['2**10 = 1024, 3**4, src/**/⟦x⟧.ts, a/**/b', '2**10 = 1024, 3**4, src/**/⟦x⟧.ts, a/**/b'],
  ['__⟦fett⟧__ und _kursiv_, __init, a_b_c', '⟦fett⟧ und kursiv, __init, a_b_c'],
  ['`__init__` und `2**3**4`, ***beides***', '__init__ und 2**3**4, beides'],
  ['**⟦Wort⟧**, ⟦**Wort**⟧, **Wort**teil', '⟦Wort⟧, ⟦Wort⟧, Wortteil'],
])('%j reads as plain text', (markdown, text) => {
  expect(plainSnippet(markdown)).toBe(text)
})
