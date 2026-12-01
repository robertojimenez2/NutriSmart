import { connection } from "next/server";

export async function GET() {
  await connection();
  const demo = process.env.DEMO_BANNER === "1";
  const cuerpo = demo
    ? "User-Agent: *\nDisallow: /\n"
    : "User-Agent: *\nAllow: /\n";

  return new Response(cuerpo, {
    headers: {
      "content-type": "text/plain; charset=utf-8",
      "cache-control": "no-store",
    },
  });
}
