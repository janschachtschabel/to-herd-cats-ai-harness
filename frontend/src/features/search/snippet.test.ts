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
  ['⟦Urlaub⟧ abstimmen\\\nund eintragen\\ bitte', '⟦Urlaub⟧ abstimmen und eintragen bitte'],
  ['> [!tip] Gut ⟦planen⟧\n> früh', 'Gut ⟦planen⟧ früh'],
  ['so > [!warning]- ⟦Frist⟧', 'so > ⟦Frist⟧'],
  ['**⟦Wort⟧**, ⟦**Wort**⟧, **Wort**teil', '⟦Wort⟧, ⟦Wort⟧, Wortteil'],
])('%j reads as plain text', (markdown, text) => {
  expect(plainSnippet(markdown)).toBe(text)
})

const ID = '01a2cc5f-99ef-7747-91fe-d05fb8d5222d'

// The server cuts a snippet out of its text at any word: what is left of a mention or a link
// at an edge reads as its name, never as brackets, ids and halves of addresses.
test.each([
  [`der ⟦Plan⟧ für @[Mia Berg](user:${ID.slice(0, 20)}`, 'der ⟦Plan⟧ für @Mia Berg'],
  ['der ⟦Plan⟧ für @[Mia Berg](user', 'der ⟦Plan⟧ für @Mia Berg'],
  ['der ⟦Plan⟧ für @[Mia Berg]', 'der ⟦Plan⟧ für @Mia Berg'],
  ['der ⟦Plan⟧ für @[Mia', 'der ⟦Plan⟧ für @Mia'],
  [`Berg](user:${ID}) hat den ⟦Plan⟧`, 'Berg hat den ⟦Plan⟧'],
  [`user:${ID}) hat den ⟦Plan⟧`, 'hat den ⟦Plan⟧'],
  ['91fe-d05fb8d5222d) hat den ⟦Plan⟧', 'hat den ⟦Plan⟧'],
  ['d05fb8d5222d) hat den ⟦Plan⟧', 'hat den ⟦Plan⟧'],
  ['der ⟦Plan⟧ [hier](https://example.com/a … und der ⟦Plan⟧', 'der ⟦Plan⟧ hier … und der ⟦Plan⟧'],
  ['ein ⟦Plan⟧ und [[Handbuch|das', 'ein ⟦Plan⟧ und das'],
  ['ein ⟦Plan⟧ und [[Hand', 'ein ⟦Plan⟧ und Hand'],
  ['[hier](https://⟦example⟧.com/a', '[hier](https://⟦example⟧.com/a'],
  ['c460b8d5)! Der ⟦Plan⟧', '! Der ⟦Plan⟧'],
  ['Woche]]: der ⟦Plan⟧', 'Woche: der ⟦Plan⟧'],
  ['Handbuch|diese Woche]]: der ⟦Plan⟧', 'diese Woche: der ⟦Plan⟧'],
  ['3) dritte ⟦Sache⟧ [offen', '3) dritte ⟦Sache⟧ [offen'],
  ['(siehe oben) a[0] und ⟦b⟧[1]', '(siehe oben) a[0] und ⟦b⟧[1]'],
])('what the cut left in %j reads as its name', (markdown, text) => {
  expect(plainSnippet(markdown)).toBe(text)
})
