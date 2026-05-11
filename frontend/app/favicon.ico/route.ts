import { readFile } from "node:fs/promises";
import { join } from "node:path";

export async function GET() {
  const iconPath = join(process.cwd(), "app", "icon.svg");
  const body = await readFile(iconPath, "utf-8");

  return new Response(body, {
    headers: {
      "Content-Type": "image/svg+xml",
      "Cache-Control": "public, max-age=86400",
    },
  });
}