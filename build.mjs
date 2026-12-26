import { build } from "esbuild";
import { readFileSync as read, writeFileSync } from "node:fs";
const js = (
  await build({
    entryPoints: ["src/main.tsx"],
    bundle: true,
    jsx: "automatic",
    write: false,
    minify: true,
    define: { "process.env.NODE_ENV": '"production"' },
  })
).outputFiles[0].text;
const css = read("src/globals.css", "utf8").replace(
  /url\(\/(\w+.webp)\)/g,
  (_, name) =>
    "url(data:image/webp;base64," +
    read("src/" + name).toString("base64") +
    ")",
);
const licenses = ["react", "react-dom", "scheduler", "lucide-react"]
  .map((p) => read("node_modules/" + p + "/LICENSE", "utf8"))
  .join("\n");
writeFileSync(
  "index.html",
  `<!doctype html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Lumiro · Schulportal</title>
<script type="application/json" id="config">{"url":"","key":""}</script>
<style>${css}</style></head><body><div id="root"></div><script>${js}</script><!--${licenses}--></body></html>`,
);
