import fs from "fs";
import path from "path";
import { CHART, NAVY, TOKENS } from "./brand";

// theme.css cannot import brand.js, so this test is what keeps the two palettes the same.
const css = fs.readFileSync(path.join(__dirname, "..", "theme.css"), "utf8");
const [light, dark] = [/:root \{([^}]*)\}/, /:root\[data-theme="dark"\] \{([^}]*)\}/].map(pattern => {
  const rules = css.match(pattern)[1];
  return Object.fromEntries([...rules.matchAll(/--([a-z-]+): ([^;]+);/g)].map(([, name, value]) => [name, value]));
});

test.each([["light", light], ["dark", dark]])("the CSS variables match the %s brand tokens", (mode, vars) => {
  const t = TOKENS[mode], chart = CHART[mode];
  expect(vars).toMatchObject({
    "ui-page": t.page, "ui-surface": t.surface, "ui-subtle": t.subtle, "ui-line": t.line, "ui-ink": t.ink, "ui-muted": t.muted,
    "ui-accent": t.accent, "ui-fill": t.fill, "ui-on-fill": t.onFill, "ui-mark": t.mark, "ui-green": t.success, "ui-red": t.error,
    "ui-up": chart.up, "ui-down": chart.down,
  });
});

const luminance = hex => [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16) / 255)
  .map(v => (v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4)).reduce((sum, v, i) => sum + v * [0.2126, 0.7152, 0.0722][i], 0);
const contrast = (a, b) => { const [x, y] = [luminance(a), luminance(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };

test.each(["light", "dark"])("%s text colours stay readable on every surface they sit on", mode => {
  const t = TOKENS[mode];
  [t.page, t.surface, t.subtle].forEach(surface => [t.ink, t.muted, t.accent, t.success, t.error, t.warning]
    .forEach(text => expect(contrast(text, surface)).toBeGreaterThanOrEqual(4.5)));
  expect(contrast(t.onFill, t.fill)).toBeGreaterThanOrEqual(4.5);
});

test("navy is the logo's own navy", () => {
  expect(NAVY).toBe("#0F1B33");
  expect(TOKENS.light.fill).toBe(NAVY);
});
