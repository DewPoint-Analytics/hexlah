// Hover tooltips for the map-art layers (HTML strings; every data value is escaped). Each says where the number comes
// from and the caveat that matters for it (curated landmarks are an editorial pick).
import { esc, compact, int, pct } from "../../format.js";
import { FORT_KINDS, fortKind, WONDER_KINDS } from "../../render/art/sites.js";
import { MODE_STYLE } from "../../render/art/improvements.js";

const muted = (s) => `<span class="muted">${s}</span>`;
const num = (n, d = 1) => (n == null || !Number.isFinite(n) ? "–" : compact(n));
const sign = (x) => (x > 0 ? "+" : x < 0 ? "−" : "±");

function usd(n) {
  if (n == null || !Number.isFinite(n)) return "–";
  const a = Math.abs(n);
  if (a >= 1e12) return `$${(n / 1e12).toFixed(2)} trillion`;
  if (a >= 1e9) return `$${(n / 1e9).toFixed(a >= 1e10 ? 1 : 2)} billion`;
  if (a >= 1e6) return `$${(n / 1e6).toFixed(1)} million`;
  return `$${int(n)}`;
}

const AIR_ROLE = { L: "Main international gateway", M: "International airport", S: "Domestic airport", N: "Airstrip" };
const PORT_TYPE = { coastal: "Coastal port", great_lakes: "Great Lakes port", inland: "Inland river port" };

export const tips = {
  port(p) {
    const lines = [
      `<b>${esc(p.name)}</b> ${muted(`Seaport, ${esc(p.state || "")}`)}`,
      `#${esc(p.rank)} by cargo · <b>${num(p.tons)}</b> tonnes (${esc(p.year ?? "")})`,
    ];
    if (p.growth != null) lines.push(`${sign(p.growth)}${Math.abs(p.growth * 100).toFixed(1)}% on ${esc((p.year || 0) - 1)}`);
    if (p.teu) lines.push(`${num(p.teu)} containers (TEU)`);
    if (p.note) lines.push(esc(p.note));
    lines.push(muted("Ministry of Transport, Transport Statistics Malaysia 2024."));
    return lines.join("<br>");
  },
  airport(a) {
    const lines = [`<b>${esc(a.id)} · ${esc(a.name)}</b> ${muted(esc([a.city, a.state].filter(Boolean).join(", ")))}`];
    lines.push(esc(AIR_ROLE[a.hub] || "Airport"));
    if (a.passengers != null) lines.push(`<b>${num(a.passengers)}</b> passengers in ${esc(a.year)}`);
    if (a.movements != null) lines.push(`<b>${int(a.movements)}</b> aircraft movements in ${esc(a.year)}`);
    lines.push(muted(a.source || "OurAirports (public domain)."));
    return lines.join("<br>");
  },
  fort(f, m) {
    const comp = m.data.military?.components?.find((c) => c.id === f.component);
    const name = comp?.name || FORT_KINDS[fortKind(f.component)]?.name || "Defense site";
    const tier = { major: "Major installation", base: "Base", site: "Site" }[f.tier] || "";
    const status = { act: "", semi: " · semi-active", care: " · caretaker status" }[f.status] ?? "";
    const lines = [
      `<b>${esc(f.name)}</b> ${muted(esc(f.state || ""))}`,
      `${esc(name)}${f.joint ? " · joint base" : ""} · ${esc(tier)}${esc(status)}`,
    ];
    if (f.area_km2 != null) lines.push(`Boundary ${int(f.area_km2)} km²`);
    lines.push(muted("DoD MIRTA. Sized by boundary area: no per-base headcount is published."));
    return lines.join("<br>");
  },
  range(r, m) {
    const comp = m.data.military?.components?.find((c) => c.id === r.component);
    return [
      `<b>${esc(r.name)}</b> ${muted(esc(r.state || ""))}`,
      `Restricted ground · ${esc(comp?.name || "")} · ${int(r.area_km2)} km²`,
      muted("One of the 30 largest DoD boundaries (MIRTA), drawn on the hexes it covers."),
    ].join("<br>");
  },
  transit(ln) {
    const kind = { ktm: "KTM intercity railway", ecrl: "Intercity railway", mrt: "Mass rapid transit", lrt: "Light rail", erl: "Airport rail" }[ln.kind] || "Rail";
    const st = (ln.stations || []).map((s) => s.name);
    const lines = [`<b style="color:${esc(ln.color)}">${esc(ln.name)}</b> ${muted(esc(kind))}`];
    if (ln.note) lines.push(esc(ln.note));
    if (st.length) lines.push(`${esc(st[0])} → ${esc(st[st.length - 1])}${st.length > 2 ? ` ${muted(`via ${st.slice(1, -1).slice(0, 4).map(esc).join(", ")}${st.length > 6 ? "…" : ""}`)}` : ""}`);
    lines.push(muted("Drawn through its main stations' hexes, not the exact track."));
    return lines.join("<br>");
  },
  wonder(x, m) {
    const k = WONDER_KINDS[x.kind]?.name || "Wonder";
    const rule = m.data.wonders?.rules?.find((r) => r.id === x.rule);
    const mt = x.metrics || {};
    const lines = [`<b>${esc(x.name)}</b> ${muted(esc(x.state || ""))}`];
    if (x.rule === "unesco") lines.push(`UNESCO World Heritage Site since ${esc(mt.year)}`);
    else if (x.rule === "faith") lines.push(`Landmark mosque${mt.year ? ` · built ${esc(mt.year)}` : ""}`);
    else if (x.rule === "ru") lines.push("One of Malaysia's five Research Universities");
    else if (x.rule === "tourism") lines.push(`${esc(k)} · <b>${num(mt.visits)}</b> visitor arrivals (${esc(mt.year)})`);
    else lines.push(`${esc(k)} · hand-picked (curated, not ranked by data)`);
    if (x.note) lines.push(esc(x.note));
    if (rule?.text) lines.push(muted(esc(rule.text)));
    return lines.join("<br>");
  },
  route(rt) {
    const r = rt.route;
    const a = rt.a?.short || r.a, b = rt.b?.short || r.b;
    if (r.kind === "flight") {
      return [
        `<b>${esc(a)} ⇄ ${esc(b)}</b> ${muted(`#${esc(r.rank)} domestic air route`)}`,
        `<b>${num(r.value)}</b> passengers in ${esc(r.year)}, both directions`,
        muted(`${esc(r.source)}. Drawn as an arc between the two airports.`),
      ].join("<br>");
    }
    return [
      `<b>${esc(a)} → ${esc(b)}</b> ${muted("people moving house")}`,
      `<b>${num(r.value)}</b> people moved in ${esc(r.year)}`,
      muted(`${esc(r.source)}. Only the largest flows are published, so this is not the full picture.`),
    ].join("<br>");
  },

};
