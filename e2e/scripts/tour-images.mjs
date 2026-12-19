// Turns the tour's pictures (`npm run tour`, `e2e/tour-screens/<lang>/NN-name.png`) into
// the documents' WebP files (`docs/images/tour/<lang>/NN-name.webp`), at most WIDTH
// pixels wide. Chromium encodes them (canvas.toBlob), so no image library is needed:
//   node scripts/tour-images.mjs [en|de ...]
// The source folder can be moved with HERD_WALK_SCREENS (the folder holding en/ and de/).
import { mkdir, readdir, readFile, rm, writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { chromium } from "@playwright/test";

const WIDTH = 1440;
const QUALITY = 0.82;
const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, "..", "..");
const SOURCE = process.env.HERD_WALK_SCREENS ?? path.join(ROOT, "e2e", "tour-screens");
const TARGET = path.join(ROOT, "docs", "images", "tour");
const NAME = /^\d{2}-[a-z0-9-]+\.png$/;

async function encode(page, png) {
  const data = `data:image/png;base64,${png.toString("base64")}`;
  const webp = await page.evaluate(
    async ({ data, width, quality }) => {
      const image = new Image();
      image.src = data;
      await image.decode();
      const scale = Math.min(1, width / image.naturalWidth);
      const canvas = document.createElement("canvas");
      canvas.width = Math.round(image.naturalWidth * scale);
      canvas.height = Math.round(image.naturalHeight * scale);
      canvas.getContext("2d").drawImage(image, 0, 0, canvas.width, canvas.height);
      const blob = await new Promise((done) => canvas.toBlob(done, "image/webp", quality));
      if (!blob || blob.type !== "image/webp") throw new Error("no WebP encoder");
      const bytes = new Uint8Array(await blob.arrayBuffer());
      let text = "";
      for (const byte of bytes) text += String.fromCharCode(byte);
      return btoa(text);
    },
    { data, width: WIDTH, quality: QUALITY },
  );
  return Buffer.from(webp, "base64");
}

async function main() {
  const langs = process.argv.slice(2);
  const browser = await chromium.launch({
    executablePath: process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE || undefined,
  });
  const page = await browser.newPage();
  try {
    for (const lang of langs.length ? langs : ["en", "de"]) {
      const from = path.join(SOURCE, lang);
      const to = path.join(TARGET, lang);
      const names = (await readdir(from)).filter((name) => NAME.test(name)).sort();
      if (names.length === 0) throw new Error(`no pictures in ${from}: run npm run tour`);
      await rm(to, { recursive: true, force: true });
      await mkdir(to, { recursive: true });
      for (const name of names) {
        const webp = await encode(page, await readFile(path.join(from, name)));
        await writeFile(path.join(to, name.replace(/\.png$/, ".webp")), webp);
      }
      console.log(`${lang}: ${names.length} pictures in ${path.relative(ROOT, to)}`);
    }
  } finally {
    await browser.close();
  }
}

await main();
