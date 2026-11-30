#!/usr/bin/env node
// Removes hosting-environment-only scripts and dev packages so the frontend builds and runs standalone.
const fs = require("fs");
const path = require("path");

const root = path.resolve(__dirname, "..");
const pkgPath = path.join(root, "package.json");
const htmlPath = path.join(root, "public", "index.html");
const inlineScript = (marker) => new RegExp(`\\s*<script>(?:(?!<\\/script>)[\\s\\S])*${marker}(?:(?!<\\/script>)[\\s\\S])*<\\/script>`, "g");

// The standalone page keeps no inline or third-party scripts, so its Content-Security-Policy is script-src 'self'.
function cleanHtml(html) {
  return html
    .replace(/\s*<script src="https:\/\/assets\.emergent\.sh\/[^"]*"><\/script>/g, "")
    .replace(inlineScript("posthog"), "")
    .replace(inlineScript("PerformanceServerTiming"), "");
}

function run() {
  const pkg = JSON.parse(fs.readFileSync(pkgPath, "utf8"));
  let changed = false;
  for (const field of ["dependencies", "devDependencies"]) {
    for (const name of Object.keys(pkg[field] || {})) {
      if (name.startsWith("@emergentbase/")) {
        delete pkg[field][name];
        changed = true;
      }
    }
  }
  if (changed) fs.writeFileSync(pkgPath, JSON.stringify(pkg, null, 2) + "\n");

  const before = fs.readFileSync(htmlPath, "utf8");
  const html = cleanHtml(before);
  if (html !== before) fs.writeFileSync(htmlPath, html);

  console.log(`standalone: package.json ${changed ? "cleaned" : "already clean"}, index.html ${html !== before ? "cleaned" : "already clean"}`);
}

if (require.main === module) run();

module.exports = { cleanHtml };
