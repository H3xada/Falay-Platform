// Verifies tokens.css matches tokens.json and that text/background pairs meet WCAG AA.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

const tokens = JSON.parse(readFileSync(new URL("./tokens.json", import.meta.url), "utf8"));
const css = readFileSync(new URL("./tokens.css", import.meta.url), "utf8");

function luminance(hex) {
  const [r, g, b] = [1, 3, 5].map((i) => {
    const c = parseInt(hex.slice(i, i + 2), 16) / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

function contrast(a, b) {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
}

test("every light/dark colour token appears in tokens.css", () => {
  for (const mode of ["light", "dark"]) {
    for (const [name, value] of Object.entries(tokens.color[mode])) {
      assert.ok(css.includes(`--color-${name}: ${value};`), `${mode} ${name} missing/mismatched`);
    }
  }
});

test("text colours meet WCAG AA (4.5:1) on background and surfaces", () => {
  for (const mode of ["light", "dark"]) {
    const c = tokens.color[mode];
    for (const fg of ["text", "text-muted", "accent", "success", "warning", "danger"]) {
      for (const bg of ["background", "surface", "surface-subtle"]) {
        const ratio = contrast(c[fg], c[bg]);
        assert.ok(ratio >= 4.5, `${mode}: ${fg} on ${bg} = ${ratio.toFixed(2)}`);
      }
    }
    assert.ok(contrast(c["accent-contrast"], c.accent) >= 4.5, `${mode}: accent button text`);
  }
});
