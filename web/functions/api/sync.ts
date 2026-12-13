interface Env {
  GITHUB_TOKEN?: string;
  SYNC_PIN?: string;
}

export const onRequestPost = async (context: { request: Request; env: Env }) => {
  const { request, env } = context;

  if (!env.GITHUB_TOKEN) {
    return new Response(
      JSON.stringify({ ok: false, error: 'GITHUB_TOKEN não configurado na Cloudflare Pages.' }),
      { status: 500, headers: { 'Content-Type': 'application/json' } }
    );
  }

  let body: { pin?: string } = {};
  try {
    body = (await request.json()) as { pin?: string };
  } catch {
    body = {};
  }

  if (env.SYNC_PIN && String(body.pin || '') !== String(env.SYNC_PIN)) {
    return new Response(
      JSON.stringify({ ok: false, error: 'PIN inválido.' }),
      { status: 401, headers: { 'Content-Type': 'application/json' } }
    );
  }

  const ghRes = await fetch(
    'https://api.github.com/repos/PedrovlBarbosa/cs2-gc-analytics/actions/workflows/sync_stats.yml/dispatches',
    {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${env.GITHUB_TOKEN}`,
        Accept: 'application/vnd.github+json',
        'User-Agent': 'cs2-discordial-pages-sync',
        'X-GitHub-Api-Version': '2022-11-28',
      },
      body: JSON.stringify({ ref: 'main' }),
    }
  );

  if (!ghRes.ok) {
    const errText = await ghRes.text();
    return new Response(
      JSON.stringify({ ok: false, error: `GitHub API ${ghRes.status}: ${errText.slice(0, 180)}` }),
      { status: 502, headers: { 'Content-Type': 'application/json' } }
    );
  }

  return new Response(
    JSON.stringify({
      ok: true,
      message: 'Sincronização iniciada! O site será atualizado em ~1 minuto.',
    }),
    { status: 200, headers: { 'Content-Type': 'application/json' } }
  );
};
