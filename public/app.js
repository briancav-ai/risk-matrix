const $ = (s) => document.querySelector(s);
const el = (tag, props = {}, ...kids) => { const e = Object.assign(document.createElement(tag), props); e.append(...kids); return e; };
const level = (s) => s >= 15 ? "critical" : s >= 9 ? "high" : s >= 5 ? "moderate" : "low";
let risks = [], selected = null;

async function load() {
  $("#error").hidden = true;
  try {
    const r = await fetch("/api/risks"); const d = await r.json();
    if (!r.ok) throw new Error(d.error);
    risks = d.risks; $("#source").textContent = "Source: " + d.source; $("#count").textContent = risks.length + " scored risks";
    renderMatrix(); renderDetail();
  } catch (e) { $("#error").textContent = "Could not load RAID log: " + e.message; $("#error").hidden = false; }
}

function renderMatrix() {
  const m = $("#matrix"); m.replaceChildren();
  for (let imp = 5; imp >= 1; imp--) {          // highest impact on top
    m.append(el("div", { className: "axis", textContent: imp }));
    for (let p = 1; p <= 5; p++) {              // highest probability on right
      const n = risks.filter(r => r.impact === imp && r.probability === p).length;
      const c = el("button", { className: `cell ${level(imp * p)} ${n ? "" : "empty"}`, textContent: n || "·", disabled: !n });
      c.setAttribute("aria-label", `Impact ${imp}, probability ${p}: ${n} risks`);
      if (selected && selected.i === imp && selected.p === p) c.classList.add("selected");
      c.onclick = () => { selected = { i: imp, p }; renderMatrix(); renderDetail(); };
      m.append(c);
    }
  }
  m.append(el("div")); for (let p = 1; p <= 5; p++) m.append(el("div", { className: "axis", textContent: p }));
}

function renderDetail() {
  const d = $("#detail"); d.replaceChildren();
  if (!selected) return d.append(el("p", { className: "muted", textContent: "Select a cell to see its risks." }));
  const list = risks.filter(r => r.impact === selected.i && r.probability === selected.p);
  d.append(el("h2", { textContent: `Impact ${selected.i} × Probability ${selected.p}` }),
    el("div", { className: "muted", textContent: `${list.length} risk(s) · score ${selected.i * selected.p} (${level(selected.i * selected.p)})` }));
  for (const r of list) {
    const rows = [["Description", r.description], ["Owner", r.owner], ["Due date", r.due], ["Mitigating action", r.mitigation],
      ["Milestone impacted", r.milestone], ["Release impacted", r.release]];
    const dl = el("dl"); rows.forEach(([k, v]) => dl.append(el("dt", { textContent: k }), el("dd", { textContent: v || "—" })));
    const status = el("span"), preview = el("div", { className: "preview", hidden: true });
    const btn = el("button", { className: "primary", textContent: "Flag to leadership" });
    btn.onclick = () => flag(r, btn, status, preview);
    d.append(el("div", { className: "risk" }, el("h3", { textContent: r.id }), dl, el("div", { className: "actions" }, btn, status), preview));
  }
}

async function flag(r, btn, status, preview) {
  btn.disabled = true; status.className = ""; status.textContent = "Posting…";
  try {
    const res = await fetch("/api/flag", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ id: r.id }) });
    const d = await res.json(); if (!res.ok) throw new Error(d.error);
    status.className = "ok";
    status.textContent = d.sent ? `Posted to #${d.channel}` : `Demo mode: not sent (no Slack token). Preview for #${d.channel}:`;
    if (d.demo) { preview.hidden = false; preview.textContent = d.message.blocks.map(b => b.text?.text ?? b.fields?.map(f => f.text.replace("\n", ": ")).join("\n") ?? "").filter(Boolean).join("\n\n"); }
  } catch (e) { status.className = "error"; status.textContent = e.message; }
  btn.disabled = false;
}

$("#refresh").onclick = load; load();
