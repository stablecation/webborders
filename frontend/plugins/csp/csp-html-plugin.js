// Adds a Content-Security-Policy <meta> tag to the production index.html, derived from what the page really loads.
// Inline scripts are allowed by hash (computed after minification), never by 'unsafe-inline'.
const crypto = require("crypto");

const sha256 = (text) => `'sha256-${crypto.createHash("sha256").update(text, "utf8").digest("base64")}'`;
const unique = (items) => [...new Set(items.filter(Boolean))];
const originOf = (url) => {
  try {
    return new URL(url).origin;
  } catch {
    return null;
  }
};

function buildPolicy(html, { apiUrl } = {}) {
  const inlineScripts = [...html.matchAll(/<script(?![^>]*\ssrc=)[^>]*>([\s\S]*?)<\/script>/gi)].map((m) => m[1]).filter((code) => code.trim());
  const scriptOrigins = [...html.matchAll(/<script[^>]*\ssrc=["']?(https?:\/\/[^"'\s>]+)/gi)].map((m) => originOf(m[1]));
  const analyticsOrigins = [...html.matchAll(/api_host:\s*["'](https:\/\/[^"']+)["']/g)].map((m) => originOf(m[1]));
  const directives = {
    "default-src": ["'self'"],
    "script-src": ["'self'", ...inlineScripts.map(sha256), ...scriptOrigins, ...analyticsOrigins],
    "style-src": ["'self'", "'unsafe-inline'", "https://fonts.googleapis.com"],
    "font-src": ["'self'", "https://fonts.gstatic.com", "data:"],
    "img-src": ["'self'", "data:", "blob:"],
    "connect-src": ["'self'", originOf(apiUrl), ...analyticsOrigins],
    // MapLibre GL runs its tile and GeoJSON workers from blob: URLs.
    "worker-src": ["'self'", "blob:"],
    "child-src": ["'self'", "blob:"],
    "manifest-src": ["'self'"],
    "object-src": ["'none'"],
    "base-uri": ["'self'"],
    "form-action": ["'self'"],
  };
  return Object.entries(directives).map(([name, values]) => `${name} ${unique(values).join(" ")}`).join("; ");
}

function applyCsp(html, options) {
  if (/<meta[^>]+http-equiv=["']?Content-Security-Policy/i.test(html)) {
    throw new Error("CspHtmlPlugin: index.html already declares a Content-Security-Policy");
  }
  const meta = `<meta http-equiv="Content-Security-Policy" content="${buildPolicy(html, options)}">`;
  const anchor = html.match(/<meta[^>]*charset=[^>]*>/i) || html.match(/<head[^>]*>/i);
  if (!anchor) throw new Error("CspHtmlPlugin: index.html has no <head>");
  return html.replace(anchor[0], () => anchor[0] + meta);
}

class CspHtmlPlugin {
  constructor(options = {}) {
    this.options = options;
  }

  apply(compiler) {
    compiler.hooks.compilation.tap("CspHtmlPlugin", (compilation) => {
      const htmlPlugin = compiler.options.plugins.find((p) => p && p.constructor && p.constructor.name === "HtmlWebpackPlugin");
      if (!htmlPlugin) throw new Error("CspHtmlPlugin: HtmlWebpackPlugin not found");
      htmlPlugin.constructor.getHooks(compilation).beforeEmit.tap("CspHtmlPlugin", (data) => {
        data.html = applyCsp(data.html, this.options);
        return data;
      });
    });
  }
}

module.exports = { CspHtmlPlugin, applyCsp, buildPolicy };
