// 디스코드 "정리본 보기" 버튼을 받아 GitHub 의 digest.yml 을 실행하는 Cloudflare Worker.
// 설정값: DISCORD_PUBLIC_KEY(공개 값), GITHUB_TOKEN(비밀, 이 저장소의 Actions 쓰기 권한)
const WORKFLOW = "https://api.github.com/repos/kimjony94-hub/epl-transfer-alert/actions/workflows/digest.yml";
const REST_MINUTES = 10;
const MAX_AGE_SECONDS = 300;

const bytes = (hex) => Uint8Array.from(hex.match(/../g) ?? [], (h) => parseInt(h, 16));

// 디스코드가 보낸 요청인지 서명으로 확인한다. 이 확인이 없으면 주소를 아는 누구나 실행할 수 있다.
async function fromDiscord(request, body, publicKey) {
  const time = request.headers.get("X-Signature-Timestamp") ?? "";
  // 예전에 받은 정상 신호를 다시 보내 실행하는 것을 막는다
  if (!/^\d+$/.test(time) || Math.abs(Date.now() / 1000 - Number(time)) > MAX_AGE_SECONDS) return false;
  try {
    const key = await crypto.subtle.importKey("raw", bytes(publicKey), { name: "Ed25519" }, false, ["verify"]);
    const signed = new TextEncoder().encode(time + body);
    return await crypto.subtle.verify("Ed25519", key, bytes(request.headers.get("X-Signature-Ed25519") ?? ""), signed);
  } catch {
    return false;
  }
}

async function github(env, path, init) {
  const reply = await fetch(WORKFLOW + path, {
    ...init,
    headers: { Authorization: `Bearer ${env.GITHUB_TOKEN}`, Accept: "application/vnd.github+json", "User-Agent": "epl-transfer-alert" },
  });
  if (!reply.ok) throw new Error(`GitHub ${reply.status}`);
  return reply;
}

async function start(env) {
  try {
    // shortcut: 거의 동시에 누른 두 번은 둘 다 실행될 수 있음(차례대로 돌아 결과만 두 벌), 문제가 되면 Durable Object 로 잠금
    const [last] = (await (await github(env, "/runs?per_page=1")).json()).workflow_runs;
    if (last && last.status !== "completed") return "⏳ 이미 정리하는 중이에요. 잠시 뒤 이 채널에 올라와요.";
    if (last?.conclusion === "success" && Date.now() - Date.parse(last.updated_at) < REST_MINUTES * 60_000)
      return `📋 ${REST_MINUTES}분 안에 만든 정리본이 있어요. 채널에서 확인해 주세요.`;
    await github(env, "/dispatches", { method: "POST", body: JSON.stringify({ ref: "main" }) });
    return "⏳ 최근 7일을 정리하고 있어요. 몇 분 뒤 이 채널에 올라와요.";
  } catch (error) {
    console.error(error.message);
    return "⚠️ 정리를 시작하지 못했어요. 잠시 뒤 다시 눌러 주세요.";
  }
}

// 답을 못 고치면 "생각 중"이 계속 남으므로 몇 번 더 시도한다
async function answer(press, content) {
  for (let left = 2; ; left--) {
    let wait = 1, problem;
    try {
      const reply = await fetch(`https://discord.com/api/v10/webhooks/${press.application_id}/${press.token}/messages/@original`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ content }),
      });
      if (reply.ok) return;
      problem = `Discord ${reply.status}`;
      wait = Math.min(Number(reply.headers.get("Retry-After")) || 1, 5);
    } catch (error) {
      problem = error.message;
    }
    if (!left) return console.error(problem);
    await new Promise((resolve) => setTimeout(resolve, wait * 1000));
  }
}

export default {
  async fetch(request, env, ctx) {
    const body = await request.text();
    if (request.method !== "POST" || !(await fromDiscord(request, body, env.DISCORD_PUBLIC_KEY)))
      return new Response("invalid request signature", { status: 401 });
    const press = JSON.parse(body);
    if (press.type === 1) return Response.json({ type: 1 }); // 디스코드의 연결 확인
    if (press.type !== 3 || press.data.custom_id !== "digest") return new Response("unknown interaction", { status: 400 });
    // 3초 안에 답해야 하므로 먼저 "생각 중"을 누른 사람에게만 보이고, 결과는 그 답을 고쳐 알린다
    ctx.waitUntil(start(env).then((content) => answer(press, content)));
    return Response.json({ type: 5, data: { flags: 64 } });
  },
};
