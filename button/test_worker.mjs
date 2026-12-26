// node button/test_worker.mjs
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
const source = readFileSync(new URL("./worker.js", import.meta.url), "utf8");
const worker = (await import("data:text/javascript;base64," + Buffer.from(source).toString("base64"))).default;

const { publicKey, privateKey } = await crypto.subtle.generateKey("Ed25519", true, ["sign", "verify"]);
const hex = (buffer) => Buffer.from(buffer).toString("hex");
const env = { DISCORD_PUBLIC_KEY: hex(await crypto.subtle.exportKey("raw", publicKey)), GITHUB_TOKEN: "t" };
let runs, calls, githubStatus, discordDown = 0;
globalThis.setTimeout = (resolve) => queueMicrotask(resolve); // 재시도 대기를 건너뜀
globalThis.fetch = async (url, init = {}) => {
  calls.push([init.method ?? "GET", url, init.body]);
  if (url.includes("api.github.com") && githubStatus !== 200) return new Response("no", { status: githubStatus });
  if (init.method === "PATCH" && discordDown-- > 0) return new Response("no", { status: 500 });
  return init.method === "POST" ? new Response(null, { status: 204 }) : Response.json({ workflow_runs: runs });
};
async function send(message, { tamper = false, time = String(Math.floor(Date.now() / 1000)), last = [], status = 200 } = {}) {
  [runs, calls, githubStatus] = [last, [], status];
  const body = JSON.stringify(message), waiting = [];
  const signature = hex(await crypto.subtle.sign("Ed25519", privateKey, new TextEncoder().encode(time + body)));
  const reply = await worker.fetch(new Request("https://w", { method: "POST", body: tamper ? body + " " : body,
    headers: { "X-Signature-Ed25519": signature, "X-Signature-Timestamp": time } }), env, { waitUntil: (p) => waiting.push(p) });
  await Promise.all(waiting);
  return { status: reply.status, reply: reply.ok ? await reply.json() : null, said: calls.at(-1)?.[2], started: calls.some(([, url]) => url.endsWith("/dispatches")) };
}
const press = { type: 3, data: { custom_id: "digest" }, application_id: "1", token: "x" };
const ago = (minutes) => new Date(Date.now() - minutes * 60_000).toISOString();

assert.deepEqual((await send({ type: 1 })).reply, { type: 1 });
assert.equal((await send(press, { tamper: true })).status, 401);
const now = Math.floor(Date.now() / 1000);
for (const time of [now - 301, now + 330, "", "abc", `${now}.5`]) {
  assert.equal((await send(press, { time: String(time) })).status, 401, `time ${time}`);
  assert.equal(calls.length, 0);
}
assert.ok((await send(press, { time: String(now - 240) })).started);
assert.equal((await send(press, { tamper: true })).status, 401);
assert.equal(calls.length, 0); // 서명이 틀리면 아무것도 실행하지 않음
assert.equal((await worker.fetch(new Request("https://w"), env, {})).status, 401);
let r = await send(press);
assert.ok(r.started && r.reply.type === 5 && r.reply.data.flags === 64 && r.said.includes("정리하고 있어요"));
r = await send(press, { last: [{ status: "in_progress", updated_at: ago(1) }] });
assert.ok(!r.started && r.said.includes("이미"));
r = await send(press, { last: [{ status: "completed", conclusion: "success", created_at: ago(20), updated_at: ago(5) }] });
assert.ok(!r.started && r.said.includes("10분 안에"));
assert.ok((await send(press, { last: [{ status: "completed", conclusion: "success", updated_at: ago(11) }] })).started);
assert.ok((await send(press, { last: [{ status: "completed", conclusion: "failure", updated_at: ago(1) }] })).started); // 실패했으면 바로 다시
r = await send(press, { status: 401 });
assert.ok(!r.started && r.said.includes("시작하지 못했어요"));
const answers = () => calls.filter(([method]) => method === "PATCH").length;
discordDown = 2;
await send(press);
assert.equal(answers(), 3); // 두 번 실패해도 세 번째에 답이 바뀜
discordDown = 9;
await send(press);
assert.equal(answers(), 3); // 계속 실패하면 멈춤
console.log("ok");
