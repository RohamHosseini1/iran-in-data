import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

// One chart id contains a slash ("Swine / pigs"). Next writes that segment
// with a literal "%2F" in the filename. The sitemap URL encodes the slash
// once (%2F), and static hosts do not map that request onto the "%2F" filename.
//
// Copies:
//   faostat__Swine %2F pigs__production → faostat__Swine_pigs__production
//   faostat__Swine %2F pigs__production → faostat__Swine / pigs__production
//
// `_redirects` rewrites the public URL at the underscore file. The slash copy
// is the path a host serves when it decodes %2F before lookup. Both bodies
// match. Cloudflare deploys `out/` as it stands after this script, so the
// aliases are written there. No second `next build`.

const webRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const outDir = path.join(webRoot, "out");

// Cloudflare Pages (free) and Workers static assets (free).
const MAX_FILES = 20_000;
const MAX_BYTES = 25 * 1024 * 1024;

function removeEmptyDirs(dir) {
  for (const ent of fs.readdirSync(dir, { withFileTypes: true })) {
    if (!ent.isDirectory()) continue;
    const full = path.join(dir, ent.name);
    removeEmptyDirs(full);
    if (fs.readdirSync(full).length === 0) fs.rmdirSync(full);
  }
}

function walk(dir, found = [], predicate = () => true) {
  for (const ent of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, ent.name);
    if (predicate(ent, full)) found.push(full);
    if (ent.isDirectory()) walk(full, found, predicate);
  }
  return found;
}

if (!fs.existsSync(outDir)) {
  console.error("alias-encoded-slashes: out/ is missing, run next build first");
  process.exit(1);
}

let copied = 0;
for (const src of walk(outDir, [], (ent) => ent.name.includes("%2F"))) {
  if (!fs.statSync(src).isFile() && !fs.statSync(src).isDirectory()) continue;
  const rel = path.relative(outDir, src);
  for (const relDest of [
    rel.replaceAll(" %2F ", "_").replaceAll("%2F", "_"),
    rel.replaceAll("%2F", "/"),
  ]) {
    if (relDest === rel) continue;
    const dest = path.join(outDir, relDest);
    if (fs.existsSync(dest)) continue;
    fs.mkdirSync(path.dirname(dest), { recursive: true });
    fs.cpSync(src, dest, { recursive: true });
    copied += 1;
  }
}
console.log(`alias-encoded-slashes: wrote ${copied} alias path(s) into out/`);

// Per-route RSC segment prefetches (__next.*.txt) are not documents crawlers
// fetch. Drop them only when the export would exceed the file cap. The full
// route .txt payload stays, so client navigations still have a body to load.
let files = walk(outDir, [], (ent) => ent.isFile());
if (files.length > MAX_FILES) {
  let removed = 0;
  for (const file of files) {
    const base = path.basename(file);
    if (base.startsWith("__next.") || base.includes(".__next.")) {
      fs.rmSync(file);
      removed += 1;
    }
  }
  console.log(
    `alias-encoded-slashes: removed ${removed} RSC prefetch file(s) to fit ${MAX_FILES}`
  );
  files = walk(outDir, [], (ent) => ent.isFile());
}

// Segment files lived in a directory named exactly like the route
// (`out/en/charts/<id>/` next to `out/en/charts/<id>.html`). Once those files
// are gone, an empty directory makes static hosts treat the URL as a folder
// and stop serving the `.html`.
removeEmptyDirs(outDir);
files = walk(outDir, [], (ent) => ent.isFile());

let maxBytes = 0;
let maxPath = "";
for (const file of files) {
  const size = fs.statSync(file).size;
  if (size > maxBytes) {
    maxBytes = size;
    maxPath = path.relative(outDir, file);
  }
}

console.log(
  `alias-encoded-slashes: ${files.length} files, largest ${maxBytes} bytes (${maxPath})`
);

if (files.length > MAX_FILES) {
  console.error(
    `alias-encoded-slashes: ${files.length} files exceeds the Cloudflare limit of ${MAX_FILES}`
  );
  process.exit(1);
}
if (maxBytes > MAX_BYTES) {
  console.error(
    `alias-encoded-slashes: ${maxPath} is ${maxBytes} bytes, over the ${MAX_BYTES} byte file limit`
  );
  process.exit(1);
}
