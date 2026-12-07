// POST a Clef request body ({ state, questions }); returns Clef's raw answer. Local E1 use only.
export default {
  async fetch(request, env) {
    if (request.method !== "POST") return new Response("POST a Clef request", { status: 405 });
    const body = await request.json();
    try {
      const out = await env.AI.run("@cf/cloudflare/clef", { model: "clef", ...body });
      return Response.json(out);
    } catch (err) {
      return Response.json({ error: String(err?.message ?? err) }, { status: 502 });
    }
  },
};
