#!/usr/bin/env node
// Removes hosting-environment-only scripts and dev packages so the frontend builds and runs standalone.
const fs = require("fs");
const path = require("path");

const root = path.resolve(__dirname, "..");
const pkgPath = path.join(root, "package.json");
const htmlPath = path.join(root, "public", "index.html");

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

let html = fs.readFileSync(htmlPath, "utf8");
const before = html;
html = html.replace(/\s*<script src="https:\/\/assets\.emergent\.sh\/[^"]*"><\/script>/g, "");
html = html.replace(/\s*<script>(?:(?!<\/script>)[\s\S])*posthog(?:(?!<\/script>)[\s\S])*<\/script>/g, "");
if (html !== before) fs.writeFileSync(htmlPath, html);

console.log(`standalone: package.json ${changed ? "cleaned" : "already clean"}, index.html ${html !== before ? "cleaned" : "already clean"}`);
