// Собрать значки программы из исходников в assets/*.svg:
//   assets/icon.png (1024), assets/icon_256.png, app/web/icon.png (128),
//   assets/icon.ico (Windows: 16 px — icon_tiny, 24–32 — icon_small, 48–256 — полный рисунок),
//   assets/icon.icns (Mac: по сетке Apple, с тенью; 16–32 px упрощённые).
// Запуск: node tools/make_icons.js   (нужны playwright с chromium и python3 с Pillow)
const { chromium } = require("playwright");
const fs = require("fs"), os = require("os"), path = require("path"), { execFileSync } = require("child_process");

const ROOT = path.join(__dirname, "..");
const A = f => path.join(ROOT, "assets", f);
const TMP = fs.mkdtempSync(path.join(os.tmpdir(), "iospr-icons-"));

(async () => {
  const b = await chromium.launch();
  const pg = await b.newPage();
  async function render(svgFile, size, out) {
    const svg = fs.readFileSync(A(svgFile), "utf8");
    await pg.setViewportSize({ width: size, height: size });
    await pg.setContent(`<html><body style="margin:0;background:transparent">${svg.replace("<svg ", `<svg width="${size}" height="${size}" `)}</body></html>`);
    await pg.screenshot({ path: out, omitBackground: true, clip: { x: 0, y: 0, width: size, height: size } });
  }
  const jobs = [];
  jobs.push(["icon_tiny.svg", 16, "win_16.png"]);
  for (const s of [24, 32]) jobs.push(["icon_small.svg", s, `win_${s}.png`]);
  for (const s of [16, 32]) jobs.push(["icon_mac_small.svg", s, `mac_${s}.png`]);
  for (const s of [48, 64, 128, 256]) jobs.push(["icon.svg", s, `win_${s}.png`]);
  for (const s of [64, 128, 256, 512, 1024]) jobs.push(["icon_mac.svg", s, `mac_${s}.png`]);
  jobs.push(["icon.svg", 1024, "win_1024.png"]);
  for (const [svg, s, out] of jobs) await render(svg, s, path.join(TMP, out));
  await b.close();

  const py = `
import os, sys
from PIL import Image
T, R = sys.argv[1], sys.argv[2]
im = lambda n: Image.open(os.path.join(T, n)).convert("RGBA")
im("win_1024.png").save(os.path.join(R, "assets", "icon.png"))
im("win_256.png").save(os.path.join(R, "assets", "icon_256.png"))
im("win_128.png").save(os.path.join(R, "app", "web", "icon.png"))
sizes = [16, 24, 32, 48, 64, 128, 256]
imgs = [im("win_%d.png" % s) for s in sizes]
imgs[-1].save(os.path.join(R, "assets", "icon.ico"), format="ICO", sizes=[(s, s) for s in sizes], append_images=imgs[:-1])
mac = [im("mac_%d.png" % s) for s in (16, 32, 64, 128, 256, 512, 1024)]
mac[-1].save(os.path.join(R, "assets", "icon.icns"), format="ICNS", append_images=mac[:-1])
`;
  execFileSync(process.env.PYTHON || "python3", ["-c", py, TMP, ROOT], { stdio: "inherit" });
  fs.rmSync(TMP, { recursive: true, force: true });
  console.log("значки собраны");
})();
