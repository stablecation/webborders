/** @jest-environment node */
const crypto = require("crypto");
const fs = require("fs");
const path = require("path");
const { applyCsp, buildPolicy } = require("../../plugins/csp/csp-html-plugin");
const { cleanHtml } = require("../../scripts/standalone");

const root = path.resolve(__dirname, "../..");
const indexHtml = fs.readFileSync(path.join(root, "public/index.html"), "utf8");
const nginxHeaders = fs.readFileSync(path.join(root, "nginx-security-headers.conf"), "utf8");
const nginxHeader = (name) => (nginxHeaders.match(new RegExp(`add_header ${name} "([^"]*)" always;`)) || [])[1];
const directive = (policy, name) => policy.split("; ").find((d) => d.startsWith(`${name} `));

describe("Content-Security-Policy of the production page", () => {
  const sample = '<html><head><meta charset="utf-8"/><script>var a=1;</script><script src="https://cdn.example/x.js"></script></head></html>';

  test("allows inline scripts by hash only, never unsafe-inline or unsafe-eval", () => {
    const scripts = directive(buildPolicy(sample), "script-src");
    const hash = crypto.createHash("sha256").update("var a=1;").digest("base64");
    expect(scripts).toBe(`script-src 'self' 'sha256-${hash}' https://cdn.example`);
    expect(scripts).not.toMatch(/unsafe-inline|unsafe-eval/);
  });

  test("keeps MapLibre working and blocks plugins, foreign forms and base tags", () => {
    const policy = buildPolicy(sample, { apiUrl: "https://api.example.org/api" });
    expect(directive(policy, "worker-src")).toBe("worker-src 'self' blob:");
    expect(directive(policy, "child-src")).toBe("child-src 'self' blob:");
    expect(directive(policy, "img-src")).toBe("img-src 'self' data: blob:");
    expect(directive(policy, "connect-src")).toBe("connect-src 'self' https://api.example.org");
    expect(policy).toContain("default-src 'self'");
    expect(policy).toContain("object-src 'none'");
    expect(policy).toContain("base-uri 'self'");
    expect(policy).toContain("form-action 'self'");
  });

  test("is inserted before any script and only once", () => {
    const html = applyCsp(sample);
    expect(html.indexOf("Content-Security-Policy")).toBeGreaterThan(html.indexOf("charset"));
    expect(html.indexOf("Content-Security-Policy")).toBeLessThan(html.indexOf("<script"));
    expect(() => applyCsp(html)).toThrow(/already declares/);
  });

  test("covers every inline script of the hosted index.html", () => {
    const inline = [...indexHtml.matchAll(/<script>([\s\S]*?)<\/script>/g)];
    const scripts = directive(buildPolicy(indexHtml), "script-src");
    expect(scripts.match(/'sha256-/g) || []).toHaveLength(inline.length);
    expect(scripts).not.toMatch(/unsafe-inline|unsafe-eval/);
  });
});

describe("standalone (self-hosted) page", () => {
  const standalone = cleanHtml(indexHtml);

  test("has no inline or third-party scripts", () => {
    expect(standalone).not.toMatch(/<script/);
    expect(directive(buildPolicy(standalone), "script-src")).toBe("script-src 'self'");
  });

  test("nginx sends the same policy as a header, plus frame protection", () => {
    expect(nginxHeader("Content-Security-Policy")).toBe(`${buildPolicy(standalone)}; frame-ancestors 'none'`);
  });

  test("nginx sends the remaining browser security headers", () => {
    expect(nginxHeader("X-Content-Type-Options")).toBe("nosniff");
    expect(nginxHeader("Referrer-Policy")).toBe("no-referrer");
    expect(nginxHeader("X-Frame-Options")).toBe("DENY");
    expect(nginxHeaders).toContain("add_header Strict-Transport-Security $wb_hsts always;");
  });

  test("the page itself asks browsers not to send a referrer", () => {
    expect(indexHtml).toMatch(/<meta name="referrer" content="no-referrer"/);
  });
});
