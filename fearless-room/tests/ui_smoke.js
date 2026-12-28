/* Browser smoke test for the draft board.
 * Usage:  python3 -m http.server 8778 --directory web   (in another shell)
 *         node tests/ui_smoke.js [http://localhost:8778/]
 * Needs playwright on the PATH; it is not a dependency of the site itself.
 */
const { chromium } = require("playwright");
const URL = process.argv[2] || "http://localhost:8778/";

const checks = [];
const ok = (name, pass, got) => { checks.push({ name, pass, got }); };

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const errors = [];
  page.on("pageerror", (e) => errors.push(String(e.message)));
  page.on("console", (m) => m.type() === "error" && errors.push(m.text()));

  await page.goto(URL, { waitUntil: "networkidle" });
  await page.evaluate(() => localStorage.clear());
  await page.reload({ waitUntil: "networkidle" });
  await page.waitForTimeout(600);

  // Enter in the picker commits the highlighted champion, not the typed prefix.
  const top = page.locator("#draftUs input.champ").first();
  await top.click();
  await top.type("renek", { delay: 25 });
  await page.waitForTimeout(250);
  await page.keyboard.press("Enter");
  await page.waitForTimeout(350);
  ok("Enter commits the full name", (await top.inputValue()) === "Renekton", await top.inputValue());

  // Leaving the box without Enter resolves an unambiguous prefix.
  const mid = page.locator("#draftUs input.champ").nth(2);
  await mid.click();
  await mid.type("ryz", { delay: 25 });
  await page.locator("h1").click();
  await page.waitForTimeout(350);
  ok("blur resolves a unique prefix", (await mid.inputValue()) === "Ryze", await mid.inputValue());

  // Text that matches nothing is dropped, never stored as a champion.
  const sup = page.locator("#draftUs input.champ").nth(4);
  await sup.click();
  await sup.type("zzzz", { delay: 25 });
  await page.locator("h1").click();
  await page.waitForTimeout(350);
  ok("unmatched text is dropped", (await sup.inputValue()) === "", await sup.inputValue());

  // A locked game burns its picks for the next one.
  await page.locator("#autoGame").click();
  await page.waitForTimeout(700);
  await page.locator("#nextGame").click();
  await page.waitForTimeout(700);
  const burned = await page.locator("#burnCount").textContent();
  ok("game 1 burns 10 champions", burned.trim() === "10 champions", burned.trim());

  // The side call is present and states its sample.
  const side = await page.locator("#sideCall").innerText();
  ok("side call shows samples", /\d+% \/ \d+/.test(side), side.split("\n")[0]);

  // Mobile: no horizontal scroll.
  await page.setViewportSize({ width: 390, height: 844 });
  await page.waitForTimeout(400);
  const hscroll = await page.evaluate(
    () => document.documentElement.scrollWidth > document.documentElement.clientWidth + 1);
  ok("no horizontal scroll at 390px", hscroll === false, String(hscroll));

  ok("no console errors", errors.length === 0, errors.join(" | ") || "none");

  await browser.close();
  let bad = 0;
  for (const c of checks) {
    if (!c.pass) bad++;
    console.log(`${c.pass ? "ok  " : "FAIL"}  ${c.name}${c.pass ? "" : `  -> ${c.got}`}`);
  }
  console.log(`${checks.length - bad}/${checks.length} passed`);
  process.exit(bad ? 1 : 0);
})();
