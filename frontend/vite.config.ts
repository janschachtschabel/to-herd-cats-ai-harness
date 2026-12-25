/// <reference types="vitest/config" />
import path from 'node:path'
import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// The backend's public port (HERD_PUBLIC_PORT); override with HERD_API_PROXY.
const apiTarget = process.env.HERD_API_PROXY ?? 'http://localhost:8080'

// The live editor imports the collab process's editor (`../collab/editor.mjs`: schema,
// Y.Doc binding, load guard), so the browser builds exactly the documents the server
// turns into Markdown and the server knows what the browser's editor does on loading. Its packages
// resolve from this project (one copy of Tiptap and Yjs, whatever collab/ has installed).
const collabDir = path.resolve(import.meta.dirname, '../collab')
// Tests read the backend's source as text (the calendar's error codes,
// `features/calendars/errors.test.ts`); the dev server never serves it.
const backendApp = path.resolve(import.meta.dirname, '../backend/app')
// … and the documents, whose headings the help links' anchors must name
// (`features/shared/help/docs.test.ts`).
const docsDir = path.resolve(import.meta.dirname, '../docs')
const SHARED = [
  '@tiptap/core',
  '@tiptap/pm',
  '@tiptap/starter-kit',
  '@tiptap/extension-code-block',
  '@tiptap/extension-image',
  '@tiptap/extension-table',
  '@tiptap/extension-list',
  '@tiptap/extension-link',
  '@tiptap/extension-code',
  '@tiptap/extension-heading',
  '@tiptap/extension-collaboration',
  '@tiptap/y-tiptap',
  'mdast-util-from-markdown',
  'mdast-util-gfm',
  'micromark-extension-gfm',
  'yjs',
]

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: {
      '@': path.resolve(import.meta.dirname, './src'),
      '@collab': collabDir,
    },
    dedupe: SHARED,
  },
  server: {
    port: 5173,
    fs: { allow: ['.', collabDir, ...(process.env.VITEST ? [backendApp, docsDir] : [])] },
    proxy: { '/api': { target: apiTarget }, '/collab': { target: apiTarget, ws: true } },
  },
  build: {
    // The formulas' fonts stay files: the content security policy loads none from `data:`.
    assetsInlineLimit: (file) => (/\.(woff2?|ttf)$/.test(file) ? false : undefined),
  },
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: ['./src/test/setup.ts'],
    css: false,
    // The Obsidian plugin's tests: the package holds types alone.
    alias: { obsidian: path.resolve(import.meta.dirname, './obsidian/stub.mjs') },
  },
})
