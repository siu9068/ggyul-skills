#!/usr/bin/env node
// The re-run check before approval: is what phase 6 would write already in the theme? Each .kt or
// .swift file rendered in the scratchpad is compared with the same file in the theme directory as
// code only (comments and whitespace dropped), and its lines must appear there in the same order.
// Lines added since are allowed (a member a screen added); a value that moved is not.
//
//   node theme-check.js <rendered dir> <theme dir>
//   node theme-check.js --selftest
//
// Prints one line per rendered file: unchanged, missing, or changed with the first line not found.
// Writes nothing. Exits 0 when every file is unchanged, 1 otherwise, 2 on a usage error.

const fs = require("fs");
const path = require("path");

const code = (s) => s.replace(/\/\*[\s\S]*?\*\//g, "").split("\n")
  .map((l) => l.replace(/\/\/.*$/, "").replace(/\s+/g, "")).filter(Boolean);

function check(rendered, theme) {
  const files = fs.readdirSync(rendered).filter((f) => /\.(kt|swift)$/.test(f)).sort();
  if (!files.length) throw new Error("no rendered .kt or .swift files");
  return files.map((f) => {
    const target = path.join(theme, f);
    if (!fs.existsSync(target)) return `missing   ${target}`;
    const have = code(fs.readFileSync(target, "utf8"));
    let i = 0;
    for (const line of code(fs.readFileSync(path.join(rendered, f), "utf8"))) {
      while (i < have.length && have[i] !== line) i++;
      if (i++ >= have.length) return `changed   ${target}: not found in order: ${line}`;
    }
    return `unchanged ${target}`;
  });
}

function selftest() {
  const assert = (c, m) => { if (!c) throw new Error(`selftest: ${m}`); };
  const dir = fs.mkdtempSync(path.join(require("os").tmpdir(), "theme-check-"));
  try {
    const [r, t] = ["rendered", "theme"].map((d) => path.join(dir, d));
    fs.mkdirSync(r); fs.mkdirSync(t);
    require("assert").throws(() => check(r, t), /no rendered/);
    fs.writeFileSync(path.join(r, "Tokens.swift"), "// new header\nenum Spacing {\n    static let xs = 4\n}\nenum Radius {\n    static let xs = 4\n}\n");
    fs.writeFileSync(path.join(t, "Tokens.swift"), "/* old header */\nenum Spacing {\n  static let xs   = 4\n}\nenum Radius {\n  static let xs = 4\n  static let pill = 99 // a screen added it\n}\n");
    assert(check(r, t)[0].startsWith("unchanged"), "comments, spacing and added lines are not changes");
    fs.writeFileSync(path.join(t, "Tokens.swift"), "enum Spacing {\n static let xs = 4\n}\nenum Radius {\n static let xs = 8\n}\n");
    assert(check(r, t)[0].startsWith("changed"), "Radius.xs 8 is a change although Spacing.xs = 4 has the same text");
    fs.writeFileSync(path.join(r, "Color.kt"), "val x = 1\n");
    assert(check(r, t)[0].startsWith("missing"), "a file the theme lacks is missing");
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
  console.log("selftest: pass");
}

try {
  if (process.argv[2] === "--selftest") selftest();
  else {
    const [rendered, theme] = process.argv.slice(2);
    if (!rendered || !theme) { console.error("usage: node theme-check.js <rendered dir> <theme dir>  |  --selftest"); process.exit(2); }
    const lines = check(rendered, theme);
    for (const line of lines) console.log(line);
    if (!lines.every((l) => l.startsWith("unchanged"))) process.exitCode = 1;
  }
} catch (e) {
  console.error(`theme-check.js: ${e.message}`);
  process.exit(e.message.startsWith("selftest") ? 1 : 2);
}
