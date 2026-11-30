// Static map layers for the map art, as factories over a model (model.js) and a switch state, so the app
// (index.js) and the art gallery (web/dev/gallery.js) draw exactly the same thing.
//
//   makeLayers(model, on, {tips}) → [layer, …]   on = {roads, rail, hubs, military, wonders, trade} (booleans, read live)
//
// z slots (render/map.js Z): roads 55 and rail 56 (above rivers and borders, under city tiles), protected land 57 and
// restricted ground 58 (hatching on hexes), ports & airports 65, forts 66, wonders 67 (above city tiles, under the fog),
// name plates 68 (forts and wonders laid out together, clear of city banners and City View district plaques), trade
// routes 85 (above resources, under state names). Everything is drawn into the cached static map; nothing animates.
import { drawRoads, drawRail, drawPort, drawAirport, drawTradeRoutes, hitRoute, drawTradeMarker, ROAD_MIN_RPX } from "../../render/art/improvements.js";
import { drawFort, drawRestricted, drawProtected, drawWonder, drawPlaque } from "../../render/art/sites.js";
import { visibleSites, siteSize, hitSites } from "./model.js";
import { esc } from "../../format.js";

const inVp = (it, vp, padKm) => it.x > vp.x0 - padKm && it.x < vp.x1 + padKm && it.y > vp.y0 - padKm && it.y < vp.y1 + padKm;

/** Draw a list of sites with their painter (world transform, sizes from css px). */
function drawSites(ctx, vp, o, list, paint) {
  const s = vp.s;
  const pad = 90 / s;
  for (const it of list) {
    if (!inVp(it, vp, pad)) continue;
    const size = siteSize(it, o.Rpx) / s;
    if (it.dim) ctx.globalAlpha = 0.5;
    paint(it, size);
    ctx.globalAlpha = 1;
  }
}

export function makeLayers(model, on, { tips = {}, app = null } = {}) {
  const m = model;
  // A site moved off its city tile says so under its tooltip (the numbers are always the true site's).
  const moved = (it, html) => {
    if (!html || !it.nudged || typeof html !== "string") return html;
    const city = m.w.cityByCell.get(it.cell);
    const where = city ? `${esc(city.name)}'s city hex` : "a city hex";
    return `${html}<br><span class="muted">Drawn on the next hex so it stays visible; its true location falls in ${where}.</span>`;
  };
  const ver = () => `v${m.version}`;
  const grid = () => m.w.grid;
  // While a lens colours the map, roads and rail fade so the data stays readable.
  const lensAlpha = (o) => (o.lens ? 0.55 : 1);

  const roads = {
    id: "roads", z: 55, minRpx: ROAD_MIN_RPX,
    visible: () => !!on.roads && !!m.net,
    sig: ver,
    draw(ctx, vp, w, o) {
      ctx.globalAlpha = lensAlpha(o);
      drawRoads(ctx, m.net, vp, o);
    },
  };
  const rail = {
    id: "rail", z: 56, minRpx: ROAD_MIN_RPX,
    visible: () => !!on.rail && !!m.net,
    sig: ver,
    draw(ctx, vp, w, o) {
      ctx.globalAlpha = lensAlpha(o);
      drawRail(ctx, m.net, vp, o);
    },
  };
  // ECRL, MRT, LRT, monorail and airport rail: coloured lines through their main stations' hexes.
  const transitW = (o) => Math.max(1.6, Math.min(7, o.Rpx * 0.07));
  const segPts = (sg, off) => [sg.x0 + sg.nx * off, sg.y0 + sg.ny * off, sg.x1 + sg.nx * off, sg.y1 + sg.ny * off];
  const transit = {
    id: "transit", z: 58, minRpx: 3,
    visible: () => !!on.transit && m.transit.length > 0,
    sig: () => `${ver()}|${app?.cityView?.city ? 1 : 0}`,
    // Drawn like the freight arcs: a pale glow, a dark edge, the line's colour in dashes, and round train medallions.
    draw(ctx, vp, w, o) {
      const s = vp.s, lw = transitW(o) / s, gap = lw * 1.6;
      const urbanOk = o.Rpx >= 9;
      const shown = m.transit.filter((ln) => (ln.kind === "lrt" || ln.kind === "mrt" || ln.kind === "erl" ? urbanOk : true));
      const widthOf = (ln) => (ln.kind === "ecrl" ? Math.max(lw * 2.2, 5 / s) : ln.kind === "ktm" ? lw * 1.6 : lw);
      const trace = (ln) => {
        ctx.beginPath();
        for (const sg of ln.segs) {
          const [x0, y0, x1, y1] = segPts(sg, sg.slot * gap);
          ctx.moveTo(x0, y0);
          ctx.lineTo(x1, y1);
        }
      };
      ctx.lineCap = "round";
      ctx.lineJoin = "round";
      const inCity = !!app?.cityView?.city;
      const a0 = inCity ? 0.4 : o.lens ? 0.8 : 1;
      for (const ln of shown) {
        const wl = widthOf(ln);
        ctx.globalAlpha = a0;
        trace(ln);
        ctx.setLineDash([]);
        ctx.strokeStyle = "rgba(30,20,8,.35)";
        ctx.lineWidth = wl * 2.5 + 3.4 / s;
        ctx.stroke();
        ctx.strokeStyle = "rgba(250,241,214,.9)";
        ctx.lineWidth = wl * 2.5 + 2 / s;
        ctx.stroke();
      }
      for (const ln of shown) {
        const wl = widthOf(ln);
        trace(ln);
        ctx.lineCap = "butt";
        ctx.strokeStyle = ln.color || "#ddd";
        ctx.lineWidth = wl * 1.5;
        ctx.setLineDash(ln.status === "construction" ? [wl * 1.4, wl * 2.2] : [wl * 3.2, wl * 0.9]);
        ctx.stroke();
      }
      ctx.setLineDash([]);
      ctx.lineCap = "round";
      // medallions in screen space, about every 220 css px along each line, plus station dots
      ctx.globalAlpha = inCity ? 0.5 : 1;
      o.screen();
      const msize = Math.max(14, Math.min(28, o.Rpx * 0.4));
      for (const ln of shown) {
        let run = 110;
        for (const sg of ln.segs) {
          const [x0, y0, x1, y1] = segPts(sg, sg.slot * gap);
          const [sx0, sy0] = o.toScreen(x0, y0), [sx1, sy1] = o.toScreen(x1, y1);
          const L = Math.hypot(sx1 - sx0, sy1 - sy0);
          while (run < L) {
            const f = run / L, mx = sx0 + (sx1 - sx0) * f, my = sy0 + (sy1 - sy0) * f;
            if (mx > -30 && my > -30 && mx < (vp.x1 - vp.x0) * vp.s + 30 && my < (vp.y1 - vp.y0) * vp.s + 30) drawTradeMarker(ctx, ln.kind === "erl" ? "plane" : "rail", mx, my, msize, ln.color);
            run += 220;
          }
          run -= L;
        }
      }
      o.world();
      for (const ln of shown) {
        for (const st of ln.stations || []) {
          const x = grid().cx(st.cell), y = grid().cy(st.cell);
          if (x < vp.x0 || x > vp.x1 || y < vp.y0 || y > vp.y1) continue;
          ctx.beginPath();
          ctx.arc(x, y, Math.max(lw * 0.9, 2.2 / s), 0, Math.PI * 2);
          ctx.fillStyle = "#f5f1e6";
          ctx.fill();
          ctx.lineWidth = Math.max(1 / s, lw * 0.35);
          ctx.strokeStyle = ln.color;
          ctx.stroke();
        }
      }
    },
    hit: (x, y, Rpx) => {
      const R = grid().R, tol = Math.max(0.12 * R, (8 / Rpx) * R);
      let best = null, bd = tol;
      for (const ln of m.transit) {
        if (ln.kind !== "ecrl" && Rpx < 9) continue;
        for (const sg of ln.segs) {
          const off = sg.slot * (transitW({ Rpx }) * 1.6) * (R / Rpx);
          const [x0, y0, x1, y1] = segPts(sg, off);
          const dx = x1 - x0, dy = y1 - y0, L2 = dx * dx + dy * dy || 1;
          const t = Math.max(0, Math.min(1, ((x - x0) * dx + (y - y0) * dy) / L2));
          const d = Math.hypot(x - (x0 + t * dx), y - (y0 + t * dy));
          if (d < bd) { bd = d; best = ln; }
        }
      }
      return best ? { kind: "transit", data: best } : null;
    },
    tooltip: (it) => tips.transit?.(it.data, m) ?? null,
  };
  const protectedLand = {
    id: "protected", z: 57, minRpx: 3,
    visible: () => !!on.wonders && m.parks.length > 0,
    sig: ver,
    draw(ctx, vp, w, o) {
      if (o.lens) return; // a lens owns the hex colours
      drawProtected(ctx, m.parks, vp, o);
    },
  };
  const restricted = {
    id: "restricted", z: 58, minRpx: 3,
    visible: () => !!on.military && m.ranges.length > 0,
    sig: ver,
    draw(ctx, vp, w, o) {
      drawRestricted(ctx, m.ranges, vp, o);
    },
    hit(x, y, Rpx) {
      const cell = grid().cellAt(x, y);
      if (cell < 0) return null;
      // forts on top get their own hit first (higher z); here, the range whose hexes hold the pointer
      for (const r of m.ranges) if (r.cells.has(cell)) return { kind: "range", data: r.range };
      return null;
    },
    tooltip: (it) => tips.range?.(it.data, m) ?? null,
  };
  const hubs = {
    id: "hubs", z: 65, minRpx: 10,
    visible: () => !!on.hubs && (m.ports.length > 0 || m.airports.length > 0),
    sig: ver,
    list: (Rpx) => visibleSites(m, "hubs", [...m.ports, ...m.airports], Rpx),
    draw(ctx, vp, w, o) {
      drawSites(ctx, vp, o, hubs.list(o.Rpx), (it, size) => {
        if (it.kind === "port") drawPort(ctx, it.x, it.y, size, { tier: it.tier, type: it.data.type });
        else drawAirport(ctx, it.x, it.y, size, { tier: it.tier });
      });
    },
    warm(ctx, vp, w, o) { hubs.draw(ctx, vp, w, o); },
    hit: (x, y, Rpx) => hitSites(hubs.list(Rpx), x, y, Rpx, grid()),
    tooltip: (it) => moved(it, (it.kind === "port" ? tips.port?.(it.data, m) : tips.airport?.(it.data, m)) ?? null),
  };
  const forts = {
    id: "forts", z: 66, minRpx: 8,
    visible: () => !!on.military && m.installations.length > 0,
    sig: ver,
    list: (Rpx) => visibleSites(m, "forts", m.installations, Rpx),
    draw(ctx, vp, w, o) {
      drawSites(ctx, vp, o, forts.list(o.Rpx), (it, size) => {
        drawFort(ctx, it.fort, it.x, it.y, size, { tier: it.tier, joint: !!it.data.joint, muted: !!it.muted, coastal: it.coastal, airfield: !!it.airfield });
      });
    },
    warm(ctx, vp, w, o) { forts.draw(ctx, vp, w, o); },
    hit: (x, y, Rpx) => hitSites(forts.list(Rpx), x, y, Rpx, grid()),
    tooltip: (it) => moved(it, tips.fort?.(it.data, m) ?? null),
  };
  const wonders = {
    id: "wonders", z: 67, minRpx: 2.4,
    visible: () => !!on.wonders && m.wonders.length > 0,
    sig: ver,
    list: (Rpx) => visibleSites(m, "wonders", m.wonders, Rpx),
    draw(ctx, vp, w, o) {
      drawSites(ctx, vp, o, wonders.list(o.Rpx), (it, size) => {
        drawWonder(ctx, it.wkind, it.x, it.y, size, { variant: it.variant, motif: it.motif, rank: it.data.rank });
      });
    },
    warm(ctx, vp, w, o) { wonders.draw(ctx, vp, w, o); },
    hit: (x, y, Rpx) => hitSites(wonders.list(Rpx), x, y, Rpx, grid()),
    tooltip: (it) => moved(it, tips.wonder?.(it.data, m) ?? null),
  };
  const trade = {
    id: "trade", z: 85, minRpx: 2,
    visible: () => !!on.trade && m.routes.length > 0 && !app?.cityView?.city,
    sig: ver,
    draw(ctx, vp, w, o) {
      drawTradeRoutes(ctx, m.routes, vp, o);
    },
    hit: (x, y, Rpx) => {
      const rt = hitRoute(m.routes, x, y, Rpx, Rpx / grid().R);
      return rt ? { kind: "route", data: rt } : null;
    },
    tooltip: (it) => tips.route?.(it.data, m) ?? null,
  };

  // Name plates under the forts (major ones, close in) and wonders, laid out together in one pass (wonders first, by
  // rank), so no two overlap; each keeps clear of where city banners stand and, in the City View, of the hexes that
  // hold a district plaque.
  const cvKey = () => {
    const cv = app?.cityView;
    const city = cv?.city;
    if (!city) return "";
    const mm = cv.model;
    return `${city.id}:${(mm?.placed || []).length}:${(mm?.inCity || []).length}`;
  };
  const plates = {
    id: "plates", z: 68, minRpx: 30,
    visible: () => (!!on.wonders && m.wonders.length > 0) || (!!on.military && m.installations.length > 0),
    sig: () => `v${m.version}|${on.wonders ? 1 : 0}${on.military ? 1 : 0}|${cvKey()}`,
    draw(ctx, vp, w, o) {
      const list = [];
      if (on.wonders) list.push(...wonders.list(o.Rpx));
      if (on.military && o.Rpx >= 60) list.push(...forts.list(o.Rpx).filter((it) => it.tier === "major"));
      if (list.length) plaques(ctx, vp, o, list);
    },
  };

  // Screen rects (css px) where banner plates stand: a box above each sizeable city tile. Banners are drawn over the
  // static map every frame and depend on hover, so this is a conservative stand-in rather than their exact boxes.
  function bannerRects(o, vp) {
    const out = [];
    const floor = o.Rpx < 40 ? 1e5 : o.Rpx < 70 ? 4e4 : 0;
    const pad = 2 * m.w.grid.R;
    for (const [cell, city] of m.w.cityByCell) {
      if (!(city.population >= floor)) continue;
      const x = m.w.grid.cx(cell), y = m.w.grid.cy(cell);
      if (x < vp.x0 - pad || x > vp.x1 + pad || y < vp.y0 - pad || y > vp.y1 + pad) continue;
      const [sx, sy] = o.toScreen(x, y);
      const half = Math.min(110, 40 + String(city.name || "").length * 4);
      out.push([sx - half, sy - o.Rpx * 0.75 - (o.Rpx > 24 ? 52 : 30), sx + half, sy - o.Rpx * 0.35]);
    }
    return out;
  }

  function districtCells() {
    const mm = app?.cityView?.city ? app.cityView.model : null;
    const out = new Set();
    if (!mm) return out;
    for (const d of mm.placed || []) if (d && d.cell != null) out.add(d.cell);
    if ((mm.inCity || []).length && mm.city?.cell != null) out.add(mm.city.cell);
    return out;
  }

  // Name plates under the sites (screen space), skipping any that would overlap one already placed or a banner.
  function plaques(ctx, vp, o, list) {
    o.screen();
    const busy = districtCells();
    const placed = bannerRects(o, vp);
    // In the City View, the open metro's hexes carry district plaques, yield chips and site labels (drawn over the
    // map each frame), so no fort or wonder plate may stand on them: the dock lists those sites instead.
    const mm = app?.cityView?.city ? app.cityView.model : null;
    for (const t of mm?.tiles || []) {
      if (t?.x == null || t?.y == null) continue;
      const [hx, hy] = o.toScreen(t.x, t.y);
      placed.push([hx - o.Rpx * 0.95, hy - o.Rpx, hx + o.Rpx * 0.95, hy + o.Rpx * 1.05]);
    }
    const scale = Math.min(1.2, 0.85 + o.Rpx / 200);
    const g = m.w.grid;
    for (const it of list) {
      if (!inVp(it, vp, 0)) continue;
      if (busy.size && (busy.has(it.drawCell) || busy.has(g.cellAt(it.x, it.y)))) continue;
      const [sx, sy] = o.toScreen(it.x, it.y);
      const size = siteSize(it, o.Rpx);
      const text = it.data.short || it.data.name || "";
      if (!text) continue;
      const kind = it.kind === "fort" ? "fort" : it.wkind;
      const y = sy + size * 0.42;
      const box = drawPlaque(ctx, text, sx, y, { kind, scale, measureOnly: true });
      if (placed.some((p) => box[0] < p[2] && p[0] < box[2] && box[1] < p[3] && p[1] < box[3])) continue;
      placed.push(box);
      drawPlaque(ctx, text, sx, y, { kind, scale });
    }
    o.world();
  }

  return [roads, rail, transit, protectedLand, restricted, hubs, forts, wonders, plates, trade];
}
