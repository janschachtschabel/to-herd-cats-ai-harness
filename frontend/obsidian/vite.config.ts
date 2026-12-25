import fs from 'node:fs'
import path from 'node:path'
import { defineConfig } from 'vite'

/** The Obsidian plugin (`docs/OBSIDIAN.md`): two files beside the app, which the backend
 *  packs into the ZIP people download (`app/modules/obsidian/plugin.py`). */
const outDir = path.resolve(import.meta.dirname, '../dist/obsidian')

export default defineConfig({
  publicDir: false,
  build: {
    outDir,
    target: 'es2022',
    lib: {
      entry: path.resolve(import.meta.dirname, 'main.ts'),
      formats: ['cjs'],
      fileName: () => 'main.js',
    },
    rolldownOptions: { external: ['obsidian'], output: { exports: 'default' } },
  },
  plugins: [
    {
      name: 'manifest',
      generateBundle() {
        const source = fs.readFileSync(path.resolve(import.meta.dirname, 'manifest.json'))
        this.emitFile({ type: 'asset', fileName: 'manifest.json', source })
      },
    },
  ],
})
