// ELITE AI BRIDGE // ANY SCREEN deck (2.1).
// Five layouts, each a set of slots; each slot shows one module; the key strip shows key banks.
// The layout and the modules in it are saved on the Bridge PC for this device, per orientation.
"use strict";
const $ = id => document.getElementById(id);
let S = {};                         // live state from the Bridge (flight, navigation and combat only)
let live = false, editing = false, lastTick = 0;

// ------------------------------------------------------------------ small helpers
const BLANK = new Set(["", "-", "--", "UNKNOWN", "NONE", "NULL", "UNDEFINED", "NAN"]);
function val(v) {                 // "-" for anything Elite hasn't sent yet
  if (v === null || v === undefined) return "-";
  if (typeof v === "number") return v < 0 || !isFinite(v) ? "-" : String(v);
  const t = String(v).trim();
  return BLANK.has(t.toUpperCase()) ? "-" : t;
}
const num = v => (typeof v === "number" && v >= 0 && isFinite(v)) ? v : null;
const esc = s => String(s).replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]));
const up = s => esc(val(s)).toUpperCase();
function seg(n, pct, cls) { const on = pct === null ? 0 : Math.round(n * pct / 100);
  let h = ""; for (let i = 0; i < n; i++) h += `<i class="${i < on ? "" : "o"}"></i>`; return `<div class="seg ${cls || ""}">${h}</div>`; }
const docked = () => /DOCK/.test(String(S.gameState || "").toUpperCase()) && !/UNDOCK/.test(String(S.gameState || "").toUpperCase());
const supercruise = () => /SUPERCRUISE/.test(String(S.gameState || "").toUpperCase());
const eliteOn = () => S.connected && !/OFFLINE|NOT RUNNING|MENU/.test(String(S.gameState || "").toUpperCase());
function pipsOf(text) { const m = String(text || "").match(/SYS\s+([\d.]+)\s+ENG\s+([\d.]+)\s+WEP\s+([\d.]+)/i);
  return m ? [+m[1], +m[2], +m[3]] : null; }


// ------------------------------------------------------------------ colony (v126)
// The same NEXT STEP rules as the Bridge's Colony page. The item and station picks belong to this
// device (NEXT ITEM / NEXT STOP here don't move the PC's picks); the supply search is the Bridge's
// own, so a search started here also shows on the PC.
const CO = { picked: "", sel: -1, supplyKey: "", autoFor: "", lastDocked: "" };
const norm = x => String(x || "").toLowerCase().replace(/[^a-z0-9]/g, "");
const n0 = v => Math.round(Number(v) || 0).toLocaleString("en-US");
function colony() {
  const has = !!S.colonizationHasProject, dk = docked();
  const siteSt = String(S.colonizationStation || ""), siteSys = String(S.colonizationSystem || "");
  const raw = Array.isArray(S.colonizationRequirementRows) ? S.colonizationRequirementRows : [];
  const open = raw.filter(r => Number(r.remaining) > 0).sort((a, b) => Number(b.remaining) - Number(a.remaining));
  const req = open.concat(raw.filter(r => !(Number(r.remaining) > 0)));
  // picked item first; then cargo already aboard; then the most left
  let active = open.find(r => CO.picked && String(r.name) === CO.picked) || null;
  if (!active) for (const r of open) if (Number(r.aboard) > 0 && (!active || Number(r.aboard) > Number(active.aboard))) active = r;
  if (!active) active = open[0] || null;
  const name = active ? String(active.name) : "";
  const cap = Number(S.cargoCapacity) > 0 ? Number(S.cargoCapacity) : 0;
  const rem = active ? Number(active.remaining) : 0, aboard = active ? Number(active.aboard) || 0 : 0;
  const loadSize = cap > 0 ? Math.min(cap, rem) : rem;
  const supplyFor = String(S.colonizationSupplyCommodity || "");
  const matches = supplyFor !== "" && norm(supplyFor) === norm(name);
  const supply = matches && Array.isArray(S.colonizationSupplyRows) ? S.colonizationSupplyRows : [];
  const enough = r => Number(r.stock) < 0 || Number(r.stock) >= loadSize;
  // a new list: docked at a listed station = that one; else the nearest pad your ship fits (v186; was large
  // pads only) with enough stock for one load, then the nearest unknown pad with enough, else the nearest
  const fits = r => r.fits !== undefined ? Number(r.fits) : (String(r.pad) === "L" ? 1 : (String(r.pad) === "?" ? -1 : 0));
  const key = supplyFor + "|" + JSON.stringify(supply.map(r => [r.station, r.system]));
  const here = dk ? supply.findIndex(r => norm(r.station) === norm(S.station)) : -1;
  if (key !== CO.supplyKey) {
    CO.supplyKey = key;
    let L = -1, unk = -1;
    supply.forEach((r, i) => { if (!enough(r)) return; if (L < 0 && fits(r) === 1) L = i; if (unk < 0 && fits(r) === -1) unk = i; });
    CO.sel = here >= 0 ? here : L >= 0 ? L : unk >= 0 ? unk : (supply.length ? 0 : -1);
  } else if (here >= 0 && CO.lastDocked !== norm(S.station)) CO.sel = here;      // docking at a listed station picks it
  CO.lastDocked = dk ? norm(S.station) : "";
  if (CO.sel >= supply.length) CO.sel = supply.length ? 0 : -1;
  // NEXT STOP steps through stations that can fill the load (pad fits your ship or unknown, enough stock)
  const fit = []; supply.forEach((r, i) => { if (i === CO.sel || (fits(r) !== 0 && enough(r))) fit.push(i); });
  const stopList = fit.length > 1 ? fit : supply.map((r, i) => i);
  const buyAt = CO.sel >= 0 ? supply[CO.sel] : null;
  return { has, siteSt, siteSys, req, open, active, name, cap, rem, aboard, loadSize, supply, matches, buyAt, stopList,
    stopPos: stopList.indexOf(CO.sel), loadsLeft: cap > 0 && rem > 0 ? Math.ceil(rem / cap) : 0,
    busy: !!S.colonizationSupplyBusy, status: String(S.colonizationStatus || ""),
    progress: Math.max(0, Math.min(100, Number(S.colonizationProgressPercent) || 0)),
    atSite: has && dk && norm(S.station) === norm(siteSt),
    atSupply: !!buyAt && dk && norm(S.station) === norm(buyAt.station),
    cargoAboard: open.some(r => Number(r.aboard) > 0),
    shortLoad: !!active && cap > 0 && rem > 0 && rem < cap, buyNeed: Math.max(0, loadSize - aboard) };
}
function siteName(c) { const t = c.siteSt, i = t.indexOf(":"); return esc((i >= 0 ? t.slice(i + 1) : t).trim().toUpperCase() || "-"); }
// danger > no project > done > wrong cargo > hand over > buying here > cargo aboard > next run
function colonyCard(c) {
  const loads = v => n0(v) + (Math.round(Number(v) || 0) === 1 ? " LOAD" : " LOADS");
  const item = up(c.name), sn = siteName(c), ss = up(c.siteSys);
  const site = {l: "SITE", v: c.progress.toFixed(1) + "%", s: c.cap > 0 ? loads(S.colonizationProjectLoads) + " LEFT" : n0(S.colonizationRemainingTotal) + " T LEFT"};
  const hold = {l: "HOLD", v: n0(c.aboard) + " / " + n0(c.loadSize) + " T", s: Number(S.cargoUsed) > 0 ? n0(S.cargoUsed) + " T ABOARD" : "EMPTY"};
  const itm = {l: item !== "-" ? item : "THIS ITEM", v: loads(c.loadsLeft), s: n0(c.rem) + " T STILL NEEDED"};
  const stop = c.buyAt ? {l: c.stopList.length > 1 && c.stopPos >= 0 ? `STOP ${c.stopPos + 1} OF ${c.stopList.length}` : "STATION",
                          v: Number(c.buyAt.ly).toFixed(1) + " LY", s: "PAD " + esc(c.buyAt.pad) + " // " + (Number(c.buyAt.stock) < 0 ? "PLENTY" : n0(c.buyAt.stock) + " T")}
                       : {l: "STATION", v: "--", s: c.busy ? "SEARCHING" : "NONE PICKED"};
  const danger = S.shieldState === "DOWN" || (S.alertLabel === "ACTIVE ALERTS" && S.alertLevel === "bad");
  const wrong = String(S.colonizationWrongCargo || "");
  if (danger) { const h = num(S.hullPercent);
    return {id: "danger", lvl: "bad", tag: "DANGER", kick: S.shieldState === "DOWN" ? "SHIELDS DOWN" : "ALERT", big: h === null ? "DANGER" : "HULL " + Math.round(h) + "%",
            l2: S.alertLabel === "ACTIVE ALERTS" ? up(S.alertDetail) : "SHIELDS DOWN", l3: Number(S.cargoUsed) > 0 ? n0(S.cargoUsed) + " T OF CARGO ABOARD" : "",
            foot: "GET CLEAR // BACK TO YOUR RUN WHEN IT'S OVER"}; }
  if (!c.has) return {id: "none", lvl: "dim", tag: "COLONY", kick: "NO CONSTRUCTION SITE YET", big: "NO PROJECT", l2: "DOCK AT YOUR BUILD SITE ONCE", l3: "SO THE BRIDGE CAN SEE WHAT IT NEEDS"};
  if (c.status === "COMPLETE" || c.name === "") return {id: "complete", lvl: "ok", tag: "COLONY // " + sn, kick: sn + " // " + ss, big: "SITE COMPLETE", l2: "EVERYTHING DELIVERED", l3: "NICE WORK, COMMANDER"};
  if (wrong) return {id: "wrong", lvl: "amber", tag: "COLONY // CHECK YOUR HOLD", kick: "THE SITE DOESN'T NEED THIS", big: "WRONG CARGO", l2: up(wrong), l3: "SELL IT OR DUMP IT BEFORE YOU HAUL"};
  if (c.atSite && c.cargoAboard) return {id: "hand", lvl: "ok", tag: "DOCKED // " + sn, kick: "PRESS DELIVER // OR OPEN CONSTRUCTION SERVICES", big: "HAND OVER",
                                         l2: n0(S.cargoUsed) + " T ABOARD", l3: sn + " // " + ss, stats: [site, itm]};
  if (c.atSupply && c.buyNeed > 0) return {id: "buyhere", lvl: c.shortLoad ? "amber" : "ok", tag: "DOCKED // " + up(c.buyAt.station), kick: "OPEN THE COMMODITIES MARKET",
                                           big: "BUY " + n0(c.buyNeed) + " T", l2: item,
                                           l3: (c.shortLoad ? "NOT A FULL HOLD // " : "") + (Number(c.buyAt.price) > 0 ? n0(c.buyAt.price) + " CR EACH" : up(c.buyAt.station)),
                                           band: c.shortLoad ? n0(c.rem) + " T IS ALL THE SITE STILL NEEDS" : "", foot: "THEN // LAUNCH AND PLOT: SITE", stats: [site, hold]};
  if (c.aboard > 0) return {id: "aboard", lvl: "ok", tag: (docked() ? "DOCKED" : "ON YOUR WAY") + " // CARGO ABOARD", kick: item + " ABOARD",
                            big: n0(c.aboard) + " OF " + n0(c.loadSize) + " T", l2: "DELIVER TO " + sn, l3: ss, foot: "THEN // PLOT: SITE", stats: [site, itm]};
  const none = c.matches && !c.supply.length && !c.busy;
  return {id: "run", lvl: c.shortLoad ? "amber" : "ok", tag: "COLONY // NEXT RUN", kick: c.shortLoad ? "LAST LOAD OF THIS ITEM" : "NEXT RUN // FULL HOLD",
          big: "BUY " + n0(c.buyNeed) + " T", l2: item,
          l3: c.buyAt ? "AT " + up(c.buyAt.station) + " // " + up(c.buyAt.system) : none ? "NO STATION FOUND // TRY NEXT ITEM" : "FINDING A STATION THAT SELLS IT...",
          band: c.shortLoad ? "NOT A FULL HOLD" : "", foot: c.buyAt ? "THEN // PLOT: BUY" : "", stats: [stop, hold, site]};
}
function colonyAuto() {        // like the PC: the supply search runs by itself, once per item
  const c = colony(), k = colonyCard(c);
  if (k.id !== "run" || !c.name || c.busy || c.matches || CO.autoFor === c.name) return;
  CO.autoFor = c.name;
  send("colonization_supply_search", "FINDING " + String(c.name).toUpperCase(), {commodity: c.name, quantity: String(Math.max(1, c.loadSize))});
}
function tapRow(e) {                // v127: tap a SHOPPING LIST row to haul it, a WHERE TO BUY row to buy there
  const best = e.target.closest("[data-best]");
  if (best) {                       // v132: tap a BEST TRADES row to make it the route
    const r = (Array.isArray(S.tradeBestRows) ? S.tradeBestRows : [])[+best.dataset.best];
    if (r) send("trade_best_use_index", "USE " + up(r.commodity) + " // " + up(r.buyStation) + " TO " + up(r.sellStation), {index: String(+best.dataset.best)});
    return;
  }
  const row = e.target.closest("[data-item],[data-stop]");
  if (!row) return;
  const c = colony();
  if (row.dataset.item !== undefined) {
    if (c.atSite && c.cargoAboard) return showResult("HAUL // DELIVER WHAT'S ABOARD FIRST", "amber");
    const it = c.open.find(r => String(r.name) === row.dataset.item);
    if (!it) return;
    CO.picked = String(it.name); refreshColony(); showResult("NOW HAULING // " + up(it.name));
  } else {
    const i = +row.dataset.stop, r = c.supply[i];
    if (!r) return;
    CO.sel = i; refreshColony(); showResult("BUY AT // " + up(r.station) + " // " + up(r.system) + " // PLOT: BUY TO GO");
  }
}
const COLONY_LOCAL = {
  nextitem() { const c = colony(); if (c.open.length < 2) return; const i = c.open.indexOf(c.active);
    CO.picked = String(c.open[(i + 1) % c.open.length].name); refreshColony(); },
  nextstop() { const c = colony(); if (c.stopList.length < 2) return; CO.sel = c.stopList[(c.stopPos + 1) % c.stopList.length]; refreshColony(); },
};
function refreshColony() { drawSlots(); drawKeys(true); colonyAuto(); }

// ------------------------------------------------------------------ modules
const cr = x => { const v = Number(x) || 0, a = Math.abs(v); return (a >= 1e6 ? (v / 1e6).toFixed(1) + "M" : a >= 1e4 ? Math.round(v / 1e3) + "K" : n0(v)) + " CR"; };
function trade() {                  // v131: the Bridge's trade loop, as the phone sees it
  const s = k => { const v = S[k]; return v === undefined || v === null ? "-" : String(v); }, n = k => Number(S[k]) || 0;
  const t = {item: s("tradeCommodity"), buySys: s("tradeBuySystem"), buySt: s("tradeBuyStation"), sellSys: s("tradeSellSystem"), sellSt: s("tradeSellStation"),
             perLoop: n("tradeEstimatedProfitCycle"), planned: n("tradePlannedCargo"), used: n("cargoUsed"), cap: n("cargoCapacity"),
             loop: !!S.tradeLoopEnabled, target: n("tradeRunTargetCycles"), done: n("tradeRunCompletedCycles"), tripCr: n("tradeTripProfit"),
             tripLoops: n("tradeTripCycles"), stolen: !!S.tradeStolenAboard};
  t.has = t.buySys !== "-" || t.sellSys !== "-"; t.aboard = t.used > 0;
  return t;
}
const MODULES = {
  ship: { name: "SHIP", sub: "HULL, FUEL, SHIELDS, LOADOUT", render(big) {
    const hull = num(S.hullPercent), fuel = num(S.fuelPercent);
    const lo = Array.isArray(S.shipLoadoutKey) ? S.shipLoadoutKey : [];
    return `<div class="big1">${up(S.shipName)}</div><div class="dim" data-p="2">${up(S.shipModel)}</div>
      <div style="margin-top:.4em" class="r"><span>HULL</span><span>${hull === null ? "-" : hull + "%"}</span></div>${seg(24, hull)}
      <div class="r"><span>FUEL</span><span>${fuel === null ? "-" : fuel + "%"}</span></div>${seg(24, fuel)}
      <div class="r"><span>SHIELDS</span><span>${up(S.shieldState)}</span></div>
      ${big && lo.length ? `<div data-p="9"><div class="lbl" style="margin-top:.4em">LOADOUT</div>` + lo.slice(0, 5).map(m =>
        `<div class="r"><span>${up(m.name)}</span><span class="dim">${up(m.rating)}${m.note ? " // " + up(m.note) : ""}</span></div>`).join("") + "</div>" : ""}
      <div class="gauges"><div class="g" data-p="3"><span class="lbl">CARGO</span>${num(S.cargoUsed) === null ? "-" : S.cargoUsed + " / " + val(S.cargoCapacity) + " T"}</div>
      <div class="g" data-p="4"><span class="lbl">FSD</span>${up(S.fsdState)}</div>
      <div class="g" data-p="5"><span class="lbl">GEAR</span><span class="${S.gearState === "DOWN" ? "amber" : ""}">${up(S.gearState)}</span></div>
      <div class="g" data-p="6"><span class="lbl">HARDPOINTS</span><span class="${S.hardpointsState === "DEPLOYED" ? "amber" : ""}">${up(S.hardpointsState)}</span></div></div>`; } },
  docking: { name: "DOCKING", sub: "STATE, STATION, SYSTEM", render() {
    return `<div class="lbl" data-p="20">GAME STATE</div><div class="big1 ${eliteOn() ? "" : "amber"}">${up(S.gameState)}</div>
      <div class="r" style="margin-top:.5em"><span>STATION</span><span>${up(S.station)}</span></div>
      <div class="r"><span>SYSTEM</span><span>${up(S.system)}</span></div>
      <div class="r" data-p="3"><span>CMDR</span><span>${up(S.commander)}</span></div>
      <div data-p="4"><div class="lbl" style="margin-top:.5em">LAST ACTION</div><div>${up(S.commandOutcome)}</div></div>`; } },
  nextjump: { name: "NEXT JUMP", sub: "STAR, SCOOP, ROUTE", render() {
    const cls = val(S.nextStarClass), scoop = S.nextStarScoopable;
    const jumps = num(S.routeJumps);
    return `<div class="lbl" data-p="20">NEXT JUMP</div>
      <div style="display:flex;align-items:center;gap:.6em;margin:.3em 0"><div class="badge ${scoop === false ? "a" : ""}">${esc(cls === "-" ? "?" : cls.slice(0, 2))}</div>
      <div style="min-width:0"><div class="big1" style="font-size:1.6em;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${up(S.nextStarSystem !== undefined ? S.nextStarSystem : S.fsdTarget)}</div>
      <div class="dim">${scoop === true ? "SCOOPABLE" : scoop === false ? "NO SCOOP" : "-"}</div></div></div>
      <div class="r" data-p="3"><span>DESTINATION</span><span>${up(S.destination)}</span></div>
      <div class="r" data-p="2"><span>JUMPS LEFT</span><span>${jumps === null ? "-" : jumps}</span></div>
      <div class="r" data-p="4"><span>FSD</span><span>${up(S.fsdState)}</span></div>`; } },
  route: { name: "ROUTE LIST", sub: "THE NEXT JUMPS", render() {
    const rows = Array.isArray(S.navRouteEntries) ? S.navRouteEntries : [];
    if (!rows.length) return `<div class="lbl">ROUTE</div><div class="dim" style="margin-top:.4em">NO ROUTE PLOTTED</div>`;
    return `<div class="lbl" data-p="5">ROUTE // ${up(S.destination)}</div><div class="list" style="margin-top:.3em">` + rows.slice(0, 9).map((r, i) =>
      `<div class="r" data-p="${10 + i}"><span>${r.kind === "CURRENT" ? "&gt; " : ""}${up(r.system)}</span><span class="${r.scoopable === false ? "amber" : "dim"}">${up(r.starClass)}${r.scoopable === false ? " // NO SCOOP" : ""}</span></div>`).join("") + "</div>"; } },
  threat: { name: "THREAT / TARGET", sub: "COMBAT READOUT", render() {
    const present = !!S.combatTargetPresent, hull = num(S.combatTargetHullPercent);
    return `<div class="lbl">COMBAT // ${up(S.combatState)}</div>
      <div class="big1" style="margin:.2em 0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${present ? up(S.combatTargetName) : "NO TARGET"}</div>
      ${present ? `<div class="r"><span>STATUS</span><span class="${/WANTED/.test(String(S.combatTargetLegal).toUpperCase()) ? "amber" : ""}">${up(S.combatTargetLegal)}</span></div>
      <div class="r" data-p="4"><span>BOUNTY</span><span>${up(S.combatTargetBounty)}</span></div>
      <div class="r"><span>HULL</span><span>${hull === null ? "-" : hull + "%"}</span></div>${seg(20, hull)}` : `<div class="dim">TARGET A SHIP TO SEE IT HERE</div>`}
      <div class="r" data-p="3"><span>FIRE GROUP</span><span>${up(S.combatFireGroup)}</span></div>`; } },
  pips: { name: "PIPS", sub: "SYS / ENG / WEP", render() {
    const p = pipsOf(S.pips);
    return `<div class="lbl" data-p="20">POWER DISTRIBUTOR</div>` + ["SYS", "ENG", "WEP"].map((n, i) =>
      `<div class="r" style="margin-top:.35em"><span>${n}</span><span>${p ? p[i] : "-"}</span></div>${seg(8, p ? p[i] / 4 * 100 : null)}`).join(""); } },
  clock: { name: "LED CLOCK", sub: "LOCAL TIME", render() {
    const d = new Date(), h = d.getHours() % 12 || 12, m = String(d.getMinutes()).padStart(2, "0"), sec = String(d.getSeconds()).padStart(2, "0");
    return `<div style="height:100%;display:flex;flex-direction:column;align-items:center;justify-content:center">
      <div class="led" style="font-size:2.6em">${h}:${m}:${sec}</div><div class="lbl" style="margin-top:.4em">LOCAL TIME // ${d.getHours() < 12 ? "AM" : "PM"}</div></div>`; } },
  colony: { name: "COLONY // NEXT STEP", sub: "WHAT TO HAUL, WHERE TO BUY IT", render() {
    const c = colony(), k = colonyCard(c), cls = k.lvl === "bad" ? "bad" : k.lvl === "amber" ? "amber" : k.lvl === "dim" ? "dim" : "";
    const st = (k.stats || []).map((s, i) => `<div class="g" data-p="${7 - i}"><span class="lbl">${s.l}</span>${s.v}<span class="lbl">${s.s}</span></div>`).join("");
    return `<div class="lbl" data-p="8">${k.tag}</div>
      ${k.kick ? `<div class="dim" data-p="4">${k.kick}</div>` : ""}
      <div class="big1 ${cls}" style="margin:.1em 0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${k.big}</div>
      ${k.l2 ? `<div style="white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${k.l2}</div>` : ""}
      ${k.l3 ? `<div class="dim" data-p="3" style="white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${k.l3}</div>` : ""}
      ${k.band ? `<div class="amber" data-p="2">${k.band}</div>` : ""}
      ${st ? `<div class="gauges">${st}</div>` : ""}
      ${k.foot ? `<div class="dim" data-p="9" style="margin-top:.3em">${k.foot}</div>` : ""}`; } },
  shopping: { name: "SHOPPING LIST", sub: "WHAT THE SITE STILL NEEDS", render() {
    const c = colony();
    if (!c.has) return `<div class="lbl">SHOPPING LIST</div><div class="dim" style="margin-top:.4em">NO CONSTRUCTION SITE YET</div>`;
    const ld = r => c.cap > 0 ? Math.ceil(Number(r.remaining) / c.cap) : 0;
    return `<div class="lbl" data-p="30">${siteName(c)} // ${c.progress.toFixed(1)}% BUILT</div><div class="list" style="margin-top:.3em">` + c.req.slice(0, 24).map((r, i) => {
      const done = !(Number(r.remaining) > 0), me = c.active && r.name === c.active.name;
      return `<div class="r ${done ? "dim" : ""} ${me ? "pick" : ""}" data-p="${10 + i}"${done ? "" : ` data-item="${esc(r.name)}"`}><span>${me ? "&gt; " : ""}${up(r.name)}</span><span class="${me ? "" : "dim"}">${done ? "DONE"
        : n0(r.remaining) + " T" + (c.cap > 0 ? " // " + ld(r) + (ld(r) === 1 ? " LOAD" : " LOADS") : "")}${Number(r.aboard) > 0 && !done ? " // " + n0(r.aboard) + " ABOARD" : ""}</span></div>`; }).join("") + "</div>"; } },
  buylist: { name: "WHERE TO BUY", sub: "STATIONS SELLING THE NEXT ITEM", render() {
    const c = colony();
    if (!c.name) return `<div class="lbl">WHERE TO BUY</div><div class="dim" style="margin-top:.4em">${c.has ? "NOTHING LEFT TO BUY" : "NO CONSTRUCTION SITE YET"}</div>`;
    if (!c.supply.length) return `<div class="lbl">WHERE TO BUY // ${up(c.name)}</div><div class="dim" style="margin-top:.4em">${c.busy ? "SEARCHING..." : c.matches ? "NO STATION FOUND // TRY NEXT ITEM" : "NOT SEARCHED YET"}</div>`;
    return `<div class="lbl" data-p="30">WHERE TO BUY // ${up(c.name)}</div><div class="list" style="margin-top:.3em">` + c.supply.slice(0, 30).map((r, i) => {
      const me = i === CO.sel, low = Number(r.stock) >= 0 && Number(r.stock) < c.loadSize;
      return `<div class="r ${me ? "pick" : ""}" data-p="${10 + i}" data-stop="${i}"><span>${me ? "&gt; " : ""}${up(r.station)} <span class="dim">${up(r.system)}</span></span><span><span class="dim">${Number(r.ly).toFixed(1)} LY //</span> <span class="${(r.fits !== undefined ? Number(r.fits) === 1 : String(r.pad) === "L") ? "" : "amber"}">${esc(r.pad)}</span> <span class="dim">//</span> <span class="${low ? "amber" : ""}">${Number(r.stock) < 0 ? "PLENTY" : n0(r.stock) + " T"}</span></span></div>`; }).join("") + "</div>"; } },
  trade: { name: "TRADE // ROUTE", sub: "WHAT TO BUY, WHERE TO SELL", render() {   // v131
    const t = trade();
    if (!t.has) return `<div class="lbl">TRADE // ROUTE</div><div class="big1 dim" style="margin:.2em 0">NO ROUTE SET</div><div class="dim">PICK ONE ON THE BRIDGE TRADE PAGE</div>`;
    const leg = (w, st, sy) => `<div style="white-space:nowrap;overflow:hidden;text-overflow:ellipsis"><span class="lbl">${w}</span> ${up(st)} <span class="dim">// ${up(sy)}</span></div>`;
    const g = (l, v, s, p) => `<div class="g" data-p="${p}"><span class="lbl">${l}</span>${v}<span class="lbl">${s}</span></div>`;
    return `<div class="lbl" data-p="8">TRADE // ${t.loop ? "LOOP ON" : "ROUTE"}</div>
      <div class="amber" data-p="2">${t.aboard ? "NEXT // SELL AT " + up(t.sellSt) : "NEXT // BUY AT " + up(t.buySt)}</div>
      <div class="big1" style="margin:.1em 0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${up(t.item)}</div>
      ${leg("BUY", t.buySt, t.buySys)}${leg("SELL", t.sellSt, t.sellSys)}
      ${t.stolen ? `<div class="bad" data-p="1">STOLEN GOODS ABOARD</div>` : ""}
      <div class="gauges">${g("PER LOOP", cr(t.perLoop), n0(t.planned) + " T", 7)}${g("HOLD", n0(t.used) + " / " + n0(t.cap) + " T", t.aboard ? "LOADED" : "EMPTY", 6)}${g("THIS TRIP", cr(t.tripCr), t.target > 0 ? t.done + " / " + t.target + " LOOPS" : t.tripLoops + " LOOPS", 5)}</div>`; } },
  besttrades: { name: "BEST TRADES", sub: "TAP ONE TO MAKE IT YOUR ROUTE", render() {   // v132
    const t = trade(), rows = Array.isArray(S.tradeBestRows) ? S.tradeBestRows : [];
    const head = `<div class="lbl" data-p="30" style="white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${t.has ? "ROUTE // " + up(t.item) + " // " + up(t.buySt) + " &gt; " + up(t.sellSt) : "NO ROUTE SET"}</div>`;
    if (S.tradeBestBusy || !rows.length) return head + `<div class="${S.tradeBestBusy ? "amber" : "dim"}" style="margin-top:.4em">${S.tradeBestBusy ? "SEARCHING FOR THE BEST TRADE..." : "PRESS FIND BEST TRADE"}</div>${S.tradeBestStatus && !S.tradeBestBusy ? `<div class="dim" data-p="5" style="margin-top:.3em">${up(S.tradeBestStatus)}</div>` : ""}`;
    return head + `<div class="list" style="margin-top:.3em">` + rows.slice(0, 20).map((r, i) => {
      const me = t.has && String(r.commodity) === t.item && String(r.buyStation) === t.buySt && String(r.sellStation) === t.sellSt;
      return `<div class="r ${me ? "pick" : ""}" data-p="${10 + i}" data-best="${i}"><span>${me ? "&gt; " : ""}${up(r.commodity)}</span><span>${cr(r.profitPerLoad)} <span class="dim">// ${Number(r.legLy || 0).toFixed(0)} LY</span></span></div>
        <div class="dim" data-p="${10 + i}" data-best="${i}" style="font-size:.8em;margin:-.15em 0 .25em;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${up(r.buyStation)} &gt; ${up(r.sellStation)}</div>`; }).join("") + "</div>"; } },
  market: { name: "MARKET HERE", sub: "PRICES WHERE YOU'RE DOCKED", render() {
    const t = trade(), st = S.tradeMarketStation, ok = v => v !== undefined && v !== null && v !== "" && v !== "-";
    if (!docked() || !ok(st)) return `<div class="lbl">MARKET HERE</div><div class="dim" style="margin-top:.4em">DOCK TO SEE THIS STATION'S MARKET</div>`;
    const role = String(st) === t.buySt ? "YOUR BUY STOP" : String(st) === t.sellSt ? "YOUR SELL STOP" : "";
    const g = (l, v, p) => `<div class="g" data-p="${p}"><span class="lbl">${l}</span>${ok(v) ? (isNaN(Number(v)) ? up(v) : n0(v)) : "-"}<span class="lbl"></span></div>`;
    return `<div class="lbl" data-p="8">MARKET // ${up(st)}</div>${role ? `<div class="amber" data-p="3">${role}</div>` : ""}
      <div class="big1" style="margin:.1em 0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${t.item !== "-" ? up(t.item) : "NO COMMODITY SET"}</div>
      <div class="gauges">${g("BUY CR", S.tradeMarketBuy, 7)}${g("SELL CR", S.tradeMarketSell, 6)}${g("STOCK", S.tradeMarketStock, 5)}${g("DEMAND", S.tradeMarketDemand, 4)}</div>`; } },
  tradelog: { name: "TRADE LEDGER", sub: "LATEST BUYS AND SALES", render() {
    const rows = Array.isArray(S.tradeLedgerRows) ? S.tradeLedgerRows : [];
    if (!rows.length) return `<div class="lbl">TRADE LEDGER</div><div class="dim" style="margin-top:.4em">NO TRADES YET</div>`;
    return `<div class="lbl" data-p="30">TRADE LEDGER</div><div class="list" style="margin-top:.3em">` + rows.slice(0, 12).map((r, i) => {
      const sell = /sell/i.test(String(r.type)), p = r.profit === null || r.profit === undefined ? null : Number(r.profit);
      return `<div class="r" data-p="${10 + i}"><span><span class="dim">${esc(val(r.time)).replace(/^(\d{1,2}:\d\d):\d\d/, "$1")}</span>&nbsp; ${sell ? "SOLD" : "BOUGHT"} ${n0(r.qty)} ${up(r.commodity)}</span><span class="${sell && p !== null ? (p < 0 ? "bad" : "") : "dim"}">${sell && p !== null ? (p >= 0 ? "+" : "") + cr(p) : up(r.station)}</span></div>`; }).join("") + "</div>"; } },
  events: { name: "EVENT LOG", sub: "LATEST GAME EVENTS", render() {
    const rows = Array.isArray(S.recentEvents) ? S.recentEvents : [];
    if (!rows.length) return `<div class="lbl">EVENT LOG</div><div class="dim" style="margin-top:.4em">NOTHING YET</div>`;
    return `<div class="lbl" data-p="30">EVENT LOG</div><div class="list" style="margin-top:.3em">` + rows.slice(0, 8).map((e, i) =>
      `<div class="r" data-p="${10 + i}"><span><span class="dim">${esc(val(e.time))}</span>&nbsp; ${up(e.event)}</span><span class="dim">${up(e.summary)}</span></div>`).join("") + "</div>"; } },
};

// ------------------------------------------------------------------ key banks
// [command, title, legend, opts]   opts: hold (press and hold), g2 (grey cap)
const BANKS = {
  flight:   { name: "FLIGHT", sub: "DOCK, LAUNCH, CLEAR + JUMP", keys: () => [
    ["dock", "DOCK", "REQUEST DOCKING"], ["launch", "LAUNCH", "TAKE OFF", {hold: 1}], ["clear", "CLEAR + JUMP", "EXIT + FSD"]] },
  services: { name: "STATION SERVICES / BOOST", sub: "DOCKED: REFUEL, REPAIR, REARM // IN SPACE: BOOST", keys: () => docked()
    ? [["station_refuel", "REFUEL", "FILL THE TANK", {g2: 1}], ["station_repair", "REPAIR", "HULL + MODULES", {g2: 1}], ["station_rearm", "REARM", "RESTOCK AMMO", {g2: 1}]]
    : [["deck_boost", "BOOST", supercruise() ? "SUPERCRUISE OVERCHARGE" : "ENGINE BOOST", {g2: 1}]] },
  colony:   { name: "COLONY", sub: "PLOT: BUY, PLOT: SITE, DELIVER, NEXT ITEM, NEXT STOP", keys: () => {
    const c = colony(), handing = c.atSite && c.cargoAboard;
    const itemWhy = !c.has ? "NO PROJECT YET" : c.open.length < 2 ? "ONLY ONE ITEM LEFT" : handing ? "DELIVER WHAT'S ABOARD FIRST" : "";
    const stopWhy = !c.has ? "NO PROJECT YET" : c.atSupply ? "YOU'RE DOCKED AT THIS ONE" : c.busy ? "STILL SEARCHING" : !c.supply.length ? "NO STATIONS FOUND YET"
                  : c.stopList.length < 2 ? "ONLY ONE STATION FITS" : handing ? "NOT WHILE YOU'RE HANDING OVER" : "";
    return [
      ["nav_plot", "PLOT: BUY", c.buyAt ? up(c.buyAt.station) : "NO STATION YET", {off: c.buyAt ? "" : (c.busy ? "STILL SEARCHING" : "NO STATION PICKED YET"), body: c.buyAt ? {destination: String(c.buyAt.system), station: String(c.buyAt.station || ""), purpose: "buy:" + c.name} : null}],
      ["nav_plot", "PLOT: SITE", c.has ? siteName(c) : "NO PROJECT", {off: c.has && c.siteSys ? "" : "NO PROJECT YET", body: c.siteSys ? {destination: c.siteSys, station: String(c.siteSt || ""), purpose: "deliver"} : null}],
      ["colony_deliver", "DELIVER", "TRANSFER ALL", {off: handing ? "" : (c.has ? "DOCK AT YOUR SITE WITH ITS CARGO" : "NO PROJECT YET")}],
      ["local:nextitem", "NEXT ITEM", c.open.length > 1 && c.active ? `ITEM ${c.open.indexOf(c.active) + 1} OF ${c.open.length}` : "WHAT TO HAUL", {g2: 1, off: itemWhy}],
      ["local:nextstop", "NEXT STOP", c.stopList.length > 1 && c.stopPos >= 0 ? `STOP ${c.stopPos + 1} OF ${c.stopList.length}` : "WHERE TO BUY", {g2: 1, off: stopWhy}],
    ]; } },
  trade:    { name: "TRADE", sub: "FIND BEST, PLOT: BUY, PLOT: SELL", keys: () => {   // v131
    const t = trade(), ok = s => s && s !== "-";
    return [
      ["trade_best_search", "FIND BEST", S.tradeBestBusy ? "SEARCHING..." : "BEST TRADE NEARBY", {off: S.tradeBestBusy ? "STILL SEARCHING" : "", body: {max_start_ly: "100", max_leg_ly: "100", max_ls: "5000", min_runs: "10"}}],
      ["nav_plot", "PLOT: BUY", ok(t.buySt) ? up(t.buySt) : "NO ROUTE", {off: ok(t.buySys) ? "" : "NO ROUTE SET // PICK ONE ON THE BRIDGE", body: ok(t.buySys) ? {destination: t.buySys, station: t.buySt, purpose: "buy:" + t.item} : null}],
      ["nav_plot", "PLOT: SELL", ok(t.sellSt) ? up(t.sellSt) : "NO ROUTE", {off: ok(t.sellSys) ? "" : "NO ROUTE SET // PICK ONE ON THE BRIDGE", body: ok(t.sellSys) ? {destination: t.sellSys, station: t.sellSt, purpose: "sell:" + t.item} : null}],
    ]; } },
  nav:      { name: "NAVIGATION", sub: "PLOT HOME + BOOKMARKS", keys: () => [
    ["nav_memory_plot:home", "PLOT HOME", val(S.navHomeSystem)], ["nav_memory_plot:bookmark1", "PLOT 1", val(S.navBookmark1System)],
    ["nav_memory_plot:bookmark2", "PLOT 2", val(S.navBookmark2System)]] },
  combat:   { name: "COMBAT", sub: "TARGETS, FIRE GROUP, EGRESS", keys: () => [
    ["combat_best_target", "BEST TARGET", "FIND"], ["combat_powerplant", "POWER PLANT", "SUBSYSTEM"],
    ["combat_firegroup_next", "FIRE GROUP", "NEXT"], ["combat_egress", "EGRESS", "GET OUT", {hold: 1}]] },
};

// ------------------------------------------------------------------ layouts
// slots: [id, size] ; land/port: CSS grid templates (areas use slot ids, "k" rows are the key strip)
const LAYOUTS = {
  simple:   { name: "SIMPLE",    slots: [["a", "big"]], banks: 2,
              land: {cols: "1fr", rows: "1fr", areas: ['"a"']}, port: {cols: "1fr", rows: "1fr", areas: ['"a"']} },
  split:    { name: "SPLIT",     slots: [["a", "med"], ["b", "med"]], banks: 2,
              land: {cols: "1fr 1fr", rows: "1fr", areas: ['"a b"']}, port: {cols: "1fr", rows: "1fr 1fr", areas: ['"a"', '"b"']} },
  command:  { name: "COMMAND",   slots: [["a", "big"], ["b", "med"], ["c", "med"]], banks: 2,
              land: {cols: "1.3fr 1fr", rows: "1fr 1fr", areas: ['"a b"', '"a c"']}, port: {cols: "1fr 1fr", rows: "1.25fr .75fr", areas: ['"a a"', '"b c"']} },
  grid:     { name: "GRID",      slots: [["a", "med"], ["b", "med"], ["c", "med"], ["d", "med"]], banks: 2,
              land: {cols: "1fr 1fr", rows: "1fr 1fr", areas: ['"a b"', '"c d"']}, port: {cols: "1fr 1fr", rows: "1fr 1fr", areas: ['"a b"', '"c d"']} },
  fulldeck: { name: "FULL DECK", slots: [["a", "med"], ["b", "med"], ["c", "med"]], banks: 3,
              land: {cols: "1fr 1fr 1fr", rows: "1fr", areas: ['"a b c"']}, port: {cols: "1fr", rows: "1fr 1fr 1fr", areas: ['"a"', '"b"', '"c"']} },
  // v128: ready-made SETUPS, one per activity (any panel can still be changed by tapping it)
  flying:   { name: "FLYING",    setup: 1, slots: [["a", "big"], ["b", "med"], ["c", "med"]], banks: 2,
              land: {cols: "1.3fr 1fr", rows: "1fr 1fr", areas: ['"a b"', '"a c"']}, port: {cols: "1fr 1fr", rows: "1.25fr .75fr", areas: ['"a a"', '"b c"']}, short: {cols: "1.25fr 1fr 1fr", rows: "1fr", areas: ['"a b c"']} },
  colony:   { name: "COLONY",    setup: 1, slots: [["a", "big"], ["b", "med"]], banks: 2,                       // v126
              land: {cols: "1.35fr 1fr", rows: "1fr", areas: ['"a b"']}, port: {cols: "1fr", rows: "1.25fr 1fr", areas: ['"a"', '"b"']} },
  combat:   { name: "COMBAT",    setup: 1, slots: [["a", "big"], ["b", "med"], ["c", "med"]], banks: 2,
              land: {cols: "1.3fr 1fr", rows: "1fr 1fr", areas: ['"a b"', '"a c"']}, port: {cols: "1fr 1fr", rows: "1.25fr .75fr", areas: ['"a a"', '"b c"']}, short: {cols: "1.25fr 1fr 1fr", rows: "1fr", areas: ['"a b c"']} },
  trade:    { name: "TRADE",     setup: 1, slots: [["a", "big"], ["b", "med"], ["c", "med"]], banks: 2,         // v131, v132 three panels
              land: {cols: "1.3fr 1fr", rows: "1fr 1fr", areas: ['"a b"', '"a c"']}, port: {cols: "1fr 1fr", rows: "1.25fr .75fr", areas: ['"a a"', '"b c"']}, short: {cols: "1.25fr 1fr 1fr", rows: "1fr", areas: ['"a b c"']} },
  route:    { name: "ROUTE",     setup: 1, slots: [["a", "med"], ["b", "med"]], banks: 2,
              land: {cols: "1fr 1fr", rows: "1fr", areas: ['"a b"']}, port: {cols: "1fr", rows: "1fr 1fr", areas: ['"a"', '"b"']} },
};
const DEFAULT_FILL = {
  simple:   {slots: {a: "ship"}, keys: ["flight", "services"]},
  split:    {slots: {a: "ship", b: "nextjump"}, keys: ["flight", "services"]},
  command:  {slots: {a: "ship", b: "nextjump", c: "events"}, keys: ["flight", "services"]},
  grid:     {slots: {a: "ship", b: "nextjump", c: "threat", d: "events"}, keys: ["flight", "combat"]},
  fulldeck: {slots: {a: "ship", b: "route", c: "threat"}, keys: ["flight", "services", "combat"]},
  flying:   {slots: {a: "ship", b: "nextjump", c: "events"}, keys: ["flight", "services"]},
  colony:   {slots: {a: "colony", b: "shopping"}, keys: ["colony", "flight"]},
  combat:   {slots: {a: "threat", b: "ship", c: "pips"}, keys: ["combat", "flight"]},
  trade:    {slots: {a: "besttrades", b: "market", c: "tradelog"}, keys: ["trade", "flight"]},
  route:    {slots: {a: "nextjump", b: "route"}, keys: ["flight", "nav"]},
};
const orient = () => innerWidth >= innerHeight ? "landscape" : "portrait";
// v129: an upright phone stacks the panels one per row at a readable height and the panel area scrolls
// (the keys stay put at the bottom). Panels still stretch to fill when they all fit.
const isPhone = () => orient() === "portrait" && innerWidth <= 700;
const PHONE_MIN = {big: 250, med: 200};
function phoneTemplate(L) {
  if (L.slots.length === 1) return L.port;
  return {cols: "1fr", rows: L.slots.map(([, sz]) => `minmax(${PHONE_MIN[sz] || 200}px, 1fr)`).join(" "),
          areas: L.slots.map(([id]) => `"${id}"`)};
}
// v130: a phone held sideways (short screen): the panels get a readable height and the whole page
// scrolls; on arrival it lines up so the panels and keys fill the screen (the header is just above).
const isShort = () => orient() === "landscape" && innerHeight < 500;
let wasShort = null, alignWant = false;
function alignPage() {              // keeps trying until the page is tall enough to line up
  if (!alignWant) return;
  requestAnimationFrame(() => {
    const want = isShort() ? Math.max(0, Math.round($("main").getBoundingClientRect().top + scrollY - 8)) : 0;
    scrollTo(0, want);
    if (Math.abs(scrollY - want) < 2) alignWant = false; else setTimeout(alignPage, 120);
  });
}
function shortFit() {
  const main = $("main");
  if (!isShort()) { main.style.height = ""; return false; }
  const h = Math.max(190, innerHeight - $("deck").offsetHeight - 3 * 8) + "px";
  if (main.style.height === h) return false;
  main.style.height = h; return true;
}
function updateMore() {
  const m = $("main"), more = isPhone() && m.scrollHeight - m.scrollTop - m.clientHeight > 8;
  $("moreHint").classList.toggle("hide", !more); m.classList.toggle("more", more);
}
function defaultLayout() {          // v128: a new device starts on the FLYING setup
  return "flying";
}
function fillFor(id) { const d = DEFAULT_FILL[id]; return {layout: id, slots: {...d.slots}, keys: [...d.keys]}; }
let saved = {};                     // {landscape: {...}, portrait: {...}} from the Bridge
let cur = null, undoStack = [];

function current() {
  const o = orient();
  if (!cur || cur._o !== o) {
    const s = saved[o];
    cur = s && LAYOUTS[s.layout] ? {layout: s.layout, slots: {...s.slots}, keys: [...(s.keys || [])]} : fillFor(defaultLayout());
    cur._o = o; undoStack = [];
  }
  return cur;
}

// ------------------------------------------------------------------ drawing
function drawLayout() {
  const c = current(), L = LAYOUTS[c.layout], t = orient() === "landscape" ? (innerHeight < 500 && L.short ? L.short : L.land) : (isPhone() ? phoneTemplate(L) : L.port), main = $("main");
  document.body.classList.toggle("phone", isPhone()); document.body.classList.toggle("short", isShort());
  main.style.gridTemplateColumns = t.cols; main.style.gridTemplateRows = t.rows; main.style.gridTemplateAreas = t.areas.join(" ");
  main.innerHTML = L.slots.map(([id, size]) => `<div class="slot plate" data-slot="${id}" data-size="${size}" style="grid-area:${id}">
     <span class="scr s2"></span><span class="scr s4"></span><span class="dymo" id="lbl_${id}"></span><span class="tag">TAP TO CHANGE</span>
     <div class="crt" id="crt_${id}"></div></div>`).join("");
  for (const [id] of L.slots) main.querySelector(`[data-slot="${id}"]`).onclick = e => editing ? pickModule(id) : tapRow(e);
  main.querySelectorAll(".slot").forEach(el => el.classList.toggle("edit-on", editing));
  sizeText(); shortFit(); sizeText(); drawSlots(); drawKeys(); if (shortFit()) { sizeText(); drawSlots(); }
  main.scrollTop = 0; updateMore();
  if (isShort() !== wasShort) { wasShort = isShort(); alignWant = true; }   // only when turning the phone
  alignPage();
  const chip = ([id, l]) => `<span class="chip ${id === c.layout ? "on" : ""}" data-l="${id}">${l.name}</span>`;
  const all = Object.entries(LAYOUTS);
  $("chips").innerHTML = `<div class="chiprow"><b>SETUPS</b>${all.filter(e => e[1].setup).map(chip).join("")}</div>`
                       + `<div class="chiprow"><b>CUSTOM</b>${all.filter(e => !e[1].setup).map(chip).join("")}</div>`;
  $("chips").querySelectorAll(".chip").forEach(ch => ch.onclick = () => { pushUndo(); const n = fillFor(ch.dataset.l); n._o = orient(); cur = n; drawLayout();
    if (LAYOUTS[ch.dataset.l].setup) showResult(LAYOUTS[ch.dataset.l].name + " SETUP // TAP ANY PANEL OR KEY ROW TO CHANGE IT"); });
}
function sizeText() {             // text scales with the slot, so big screens get big readouts
  document.querySelectorAll(".slot").forEach(el => {
    const r = el.getBoundingClientRect(), big = el.dataset.size === "big";
    const fs = Math.max(18, Math.min(34, Math.min(r.width / (big ? 22 : 19), r.height / (big ? 15 : 12.5))));
    const crt = el.querySelector(".crt"); crt.dataset.fs = fs.toFixed(1); crt.style.setProperty("--fs", fs.toFixed(1) + "px");
  });
  const k = Math.max(.7, Math.min(1.3, innerWidth / 1500));
  document.documentElement.style.setProperty("--k", k.toFixed(2));
  document.documentElement.style.setProperty("--deckh", Math.round(Math.max(104, Math.min(170, innerHeight * .15))) + "px");
  document.documentElement.style.setProperty("--cancelw", Math.round(Math.max(130, Math.min(260, innerWidth * .13))) + "px");
}
const FIT_MIN = 17;                // v125: readouts never go below 17 px (was 11; the VT font reads small)
function fit(crt) {                // shrink the text until the module fits its screen, down to FIT_MIN;
  let fs = parseFloat(crt.style.getPropertyValue("--fs")) || 20, n = 0;   // still too tall: drop the least important lines
  while (crt.scrollHeight > crt.clientHeight + 1 && fs > FIT_MIN && n++ < 14) { fs = Math.max(FIT_MIN, fs * 0.93); crt.style.setProperty("--fs", fs.toFixed(1) + "px"); }
  if (crt.scrollHeight <= crt.clientHeight + 1) return;
  const drop = [...crt.querySelectorAll("[data-p]")].sort((a, b) => +b.dataset.p - +a.dataset.p);
  for (const el of drop) { if (crt.scrollHeight <= crt.clientHeight + 1) break; el.style.display = "none"; }
}
function drawSlots() {
  const c = current();
  for (const [id, size] of LAYOUTS[c.layout].slots) {
    const m = MODULES[c.slots[id]] || null, crt = $("crt_" + id), lbl = $("lbl_" + id);
    if (!crt) continue;
    lbl.textContent = m ? m.name : "EMPTY";
    const html = m ? m.render(size === "big") : `<div class="dim" style="margin-top:.5em">EMPTY SLOT${editing ? "" : " // EDIT LAYOUT TO FILL IT"}</div>`;
    if (crt._html === html) continue;          // nothing changed: leave it alone
    crt._html = html; crt.innerHTML = html; fit(crt);
  }
}
function keyHtml(k) {
  const [cmd, title, legend, o] = k, opts = o || {}, off = !!opts.off;     // v126: off = dark key that says why
  return `<button class="key ${opts.g2 ? "g2" : ""} ${eliteOn() && !off ? "lit" : ""} ${off ? "off" : ""}" data-cmd="${cmd}" ${opts.hold ? 'data-hold="1"' : ""}${off ? ` data-why="${esc(opts.off)}"` : ""}${opts.body ? ` data-body="${esc(JSON.stringify(opts.body))}"` : ""}>
    <i></i>${opts.hold ? '<span class="hold">HOLD</span>' : ""}<b>${esc(title)}</b><small>${esc(legend)}</small><span class="fill"></span></button>`;
}
let keysSig = "";
function drawKeys(force) {
  const c = current(), n = LAYOUTS[c.layout].banks;
  const banks = c.keys.slice(0, n); while (banks.length < n) banks.push("");
  const co = banks.includes("colony") ? (() => { const c = colony(); return [c.name, CO.sel, c.atSite, c.cargoAboard, c.atSupply, c.buyAt && c.buyAt.station, c.stopList.length, c.open.length, c.busy, c.has, c.siteSys]; })() : 0;
  const sig = JSON.stringify([banks, docked(), supercruise(), eliteOn(), S.navHomeSystem, S.navBookmark1System, S.navBookmark2System, editing, co, banks.includes("trade") ? [S.tradeBuySystem, S.tradeBuyStation, S.tradeSellSystem, S.tradeSellStation, S.tradeBestBusy] : 0]);
  if (sig === keysSig && !force) return;
  keysSig = sig;
  $("banks").innerHTML = banks.map((b, i) => { const B = BANKS[b];
    return `<div class="bank" data-bank="${i}" style="--n:${B ? Math.max(1, B.keys().length) : 1}"><span class="bl">${B ? B.name : "EMPTY"}</span>${B ? B.keys().map(keyHtml).join("") : '<div class="dim" style="align-self:center;font-family:VT;font-size:18px;color:#9a9583">EMPTY // EDIT TO PICK KEYS</div>'}</div>`; }).join("");
  $("deck").classList.toggle("edit-on", editing);
  $("banks").querySelectorAll(".bank").forEach(el => el.onclick = e => { if (editing) { e.stopPropagation(); pickBank(+el.dataset.bank); } });
  wireKeys($("banks"));
}

// ------------------------------------------------------------------ keys: press, hold, result
let resultTimer = 0, waitCmd = "", waitSince = 0, outcomeBefore = "";
// the result of a key shows on the second line of the status screen for 9 s
let resultText = "", resultCls = "";
function showResult(text, cls) { resultText = text; resultCls = cls || ""; clearTimeout(resultTimer); drawHeader();
  resultTimer = setTimeout(() => { resultText = ""; drawHeader(); }, 9000); }
async function send(cmdSpec, label, extra) {
  const [command, arg] = cmdSpec.split(":");
  const body = {command}; if (arg) body.slot = arg;
  if (extra) Object.assign(body, extra);
  showResult(label + " // SENDING...");
  try {
    const r = await fetch("/api/key", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body), credentials: "same-origin"});
    const j = await r.json().catch(() => ({}));
    if (r.status === 401) return start();
    if (r.status >= 300) return showResult(label + " // " + String(j.error || "REFUSED").toUpperCase(), "bad");
    waitCmd = label; waitSince = Date.now(); outcomeBefore = String(S.commandOutcome || "");
    showResult(label + " // SENT TO THE BRIDGE");
  } catch (e) { showResult(label + " // NO CONNECTION TO THE BRIDGE", "bad"); }
}
function watchOutcome() {           // show what the Bridge says about the key that was pressed
  if (!waitCmd) return;
  const o = String(S.commandOutcome || "");
  if (o && o !== outcomeBefore) {
    const u = o.toUpperCase(), bad = /FAIL|NOT |CAN'T|CANNOT|REFUS|ERROR|STOP/.test(u);
    const why = /GAME WINDOW WAS NOT FOUND|NOT RUNNING/.test(u) ? "ELITE NOT RUNNING" : u.replace(/\s+/g, " ").slice(0, 90);
    showResult(waitCmd + " // " + why, bad ? "bad" : "");
    outcomeBefore = o;
  }
  if (Date.now() - waitSince > 15000) waitCmd = "";
}
function press(btn, label) {        // v126: dark keys say why; local keys act here; some keys carry fields
  if (btn.dataset.why) return showResult(label + " // " + btn.dataset.why, "amber");
  const cmd = btn.dataset.cmd;
  if (cmd.startsWith("local:")) { const f = COLONY_LOCAL[cmd.slice(6)]; if (f) f(); return; }
  let extra = null; try { extra = btn.dataset.body ? JSON.parse(btn.dataset.body) : null; } catch (e) {}
  send(cmd, label, extra);
}
function wireKeys(root) {
  root.querySelectorAll("[data-cmd]").forEach(btn => {
    const label = (btn.querySelector("b") || btn).textContent.trim();
    if (btn.dataset.hold) {
      let t0 = 0, raf = 0, done = false;
      const fill = btn.querySelector(".fill");
      const stop = () => { cancelAnimationFrame(raf); btn.classList.remove("down"); if (fill) fill.style.height = "0";
        if (t0 && !done) showResult(label + " // PRESS AND HOLD", "amber"); t0 = 0; };
      btn.onpointerdown = e => { if (editing) return; e.preventDefault(); t0 = performance.now(); done = false; btn.classList.add("down");
        const step = now => { const k = Math.min(1, (now - t0) / 700); if (fill) fill.style.height = (k * 100) + "%";
          if (k >= 1) { done = true; t0 = 0; btn.classList.remove("down"); if (fill) fill.style.height = "0"; send(btn.dataset.cmd, label); } else raf = requestAnimationFrame(step); };
        raf = requestAnimationFrame(step); };
      btn.onpointerup = stop; btn.onpointerleave = stop; btn.onpointercancel = stop;
    } else {
      btn.onpointerdown = () => { if (!editing) btn.classList.add("down"); };
      btn.onpointerup = btn.onpointerleave = btn.onpointercancel = () => btn.classList.remove("down");
      btn.onclick = e => { if (editing && btn.dataset.cmd !== "cancel") return; e.stopPropagation(); press(btn, label); };
    }
  });
}

// ------------------------------------------------------------------ edit mode
function pushUndo() { const c = current(); undoStack.push(JSON.stringify({layout: c.layout, slots: c.slots, keys: c.keys})); if (undoStack.length > 20) undoStack.shift(); }
function setEditing(on) {
  editing = on; $("editBar").classList.toggle("hide", !on); $("editBtn").classList.toggle("hide", on);
  drawLayout(); requestAnimationFrame(() => { sizeText(); drawSlots(); alignPage(); });
}
function openVeil(html) { const v = $("veil"); v.innerHTML = html; v.classList.remove("hide"); v.onclick = e => { if (e.target === v) closeVeil(); }; }
function closeVeil() { $("veil").classList.add("hide"); $("veil").innerHTML = ""; }
function pickModule(slotId) {
  const c = current();
  openVeil(`<div class="plate picker"><span class="scr s2"></span><span class="dymo">PICK A MODULE FOR THIS SLOT</span><div class="list2">` +
    Object.entries(MODULES).map(([id, m]) => { const usedIn = Object.keys(c.slots).find(k => c.slots[k] === id && k !== slotId);
      return `<div class="opt ${c.slots[slotId] === id ? "cur" : ""}" data-m="${id}">${m.name}<small>${c.slots[slotId] === id ? "IN THIS SLOT NOW" : usedIn ? "IN ANOTHER SLOT: SWAPS" : m.sub}</small></div>`; }).join("") +
    `</div><div class="foot"><button class="small-btn" id="pkEmpty">EMPTY</button><button class="small-btn" id="pkClose">CLOSE</button></div></div>`);
  $("veil").querySelectorAll(".opt").forEach(o => o.onclick = () => { pushUndo(); const id = o.dataset.m;
    const other = Object.keys(c.slots).find(k => c.slots[k] === id && k !== slotId);
    if (other) c.slots[other] = c.slots[slotId] || ""; c.slots[slotId] = id; closeVeil(); drawSlots(); });
  $("pkEmpty").onclick = () => { pushUndo(); c.slots[slotId] = ""; closeVeil(); drawSlots(); };
  $("pkClose").onclick = closeVeil;
}
function pickBank(i) {
  const c = current();
  openVeil(`<div class="plate picker"><span class="scr s2"></span><span class="dymo">PICK THE KEYS FOR THIS BANK</span><div class="list2">` +
    Object.entries(BANKS).map(([id, b]) => { const usedAt = c.keys.indexOf(id);
      return `<div class="opt ${c.keys[i] === id ? "cur" : ""}" data-b="${id}">${b.name}<small>${c.keys[i] === id ? "HERE NOW" : usedAt >= 0 ? "IN ANOTHER BANK: SWAPS" : b.sub}</small></div>`; }).join("") +
    `</div><div class="foot"><button class="small-btn" id="pkEmpty">EMPTY</button><button class="small-btn" id="pkClose">CLOSE</button></div></div>`);
  $("veil").querySelectorAll(".opt").forEach(o => o.onclick = () => { pushUndo(); const id = o.dataset.b, at = c.keys.indexOf(id);
    while (c.keys.length <= i) c.keys.push("");
    if (at >= 0 && at !== i) c.keys[at] = c.keys[i] || ""; c.keys[i] = id; closeVeil(); drawKeys(true); });
  $("pkEmpty").onclick = () => { pushUndo(); while (c.keys.length <= i) c.keys.push(""); c.keys[i] = ""; closeVeil(); drawKeys(true); };
  $("pkClose").onclick = closeVeil;
}
async function saveLayout() {
  const c = current(), body = {orientation: orient(), layout: c.layout, slots: c.slots, keys: c.keys.filter(k => k)};
  try {
    const r = await fetch("/api/layout", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body), credentials: "same-origin"});
    if (r.ok) { saved[orient()] = body; showResult("LAYOUT SAVED ON THE BRIDGE // " + orient().toUpperCase()); }
    else showResult("LAYOUT NOT SAVED", "bad");
  } catch (e) { showResult("LAYOUT NOT SAVED // NO CONNECTION", "bad"); }
}
const FX = ["on", "low", "off"], FXN = {on: "FULL", low: "LOW", off: "OFF"};
// v102: EFFECTS is kept on the Bridge for this device (anyscreen.json), so clearing the browser's data
// doesn't lose it. A setting left in the browser by v101 is moved to the Bridge once, then removed.
let fxNow = "on";
function fxGet() { return FX.includes(fxNow) ? fxNow : "on"; }
async function fxSave(v) {
  try {
    const r = await fetch("/api/effects", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({effects: v}), credentials: "same-origin"});
    return r.ok;
  } catch (e) { return false; }
}
async function fxSet(v) {
  fxNow = v; applyFx();
  if (!(await fxSave(v))) showResult("EFFECTS NOT SAVED // NO CONNECTION", "bad");
}
async function fxLoad(fromBridge) {
  let old = ""; try { old = localStorage.getItem("eab_fx") || ""; } catch (e) {}
  if (FX.includes(fromBridge)) fxNow = fromBridge;
  else if (FX.includes(old) && await fxSave(old)) fxNow = old;
  else fxNow = "on";
  if (old) { try { localStorage.removeItem("eab_fx"); } catch (e) {} }
}
function applyFx() { const v = fxGet(); document.body.className = "fx-" + v; $("fxChip").textContent = "EFFECTS: " + FXN[v]; }

// ------------------------------------------------------------------ header + live data
function drawHeader() {
  $("lmpLink").className = "lamp tap " + (live ? "ok" : "bad"); $("lnkTxt").textContent = live ? "LINK" : "REFRESH";
  $("lmpElite").className = "lamp " + (eliteOn() ? "ok" : (S.connected ? "bad" : ""));
  $("stTop").textContent = live ? (eliteOn() ? up(S.gameState) + " // " + up(S.system) : (val(S.gameState) !== "-" ? up(S.gameState) : "ELITE NOT RUNNING")) : "RECONNECTING TO THE BRIDGE...";
  $("stBot").textContent = resultText || (live ? up(S.bridgeMessage) : "CHECK THE BRIDGE IS RUNNING AND ANY SCREEN IS ON");
  $("stBot").className = resultText ? resultCls : "";
  $("stTop").className = live && eliteOn() ? "" : "amber";
}
function tickClock() { const d = new Date(); $("clock").textContent = (d.getHours() % 12 || 12) + ":" + String(d.getMinutes()).padStart(2, "0"); }
function onState(s) { S = s || {}; lastTick = Date.now(); live = true; drawHeader(); drawSlots(); drawKeys(); watchOutcome();
  const c = current(); if (Object.values(c.slots).some(m => m === "colony" || m === "buylist") || c.keys.slice(0, LAYOUTS[c.layout].banks).includes("colony")) colonyAuto(); }

let es = null, poll = 0;
function connect() {
  lastTry = Date.now(); if (es) es.close(); clearInterval(poll);
  if (window.EventSource) {
    es = new EventSource("/api/live");
    es.onmessage = e => { try { onState(JSON.parse(e.data)); } catch (x) {} };
    es.addEventListener("unpaired", () => { es.close(); start(); });
    // v126: the Bridge pings every 5 s while nothing changes (Elite closed): the link is fine
    es.addEventListener("ping", () => { lastTick = Date.now(); if (!live) { live = true; drawHeader(); } });
    es.onerror = () => { live = false; drawHeader(); };
  } else {
    poll = setInterval(async () => { try { const r = await fetch("/api/state", {credentials: "same-origin"});
      if (r.status === 401) { clearInterval(poll); return start(); } onState((await r.json()).state); } catch (e) { live = false; drawHeader(); } }, 1000);
  }
}
// v133: the LINK light is a refresh button, and the page reconnects by itself when the phone wakes,
// comes back to this tab or gets its network back (phones pause pages while they sleep)
let lastTry = 0;
$("lmpLink").onclick = () => { $("lnkTxt").textContent = "..."; location.reload(); };
const wake = () => { if (document.visibilityState === "visible" && !$("deckView").classList.contains("hide") && Date.now() - lastTick > 6000) connect(); };
document.addEventListener("visibilitychange", wake); addEventListener("pageshow", wake); addEventListener("online", wake); addEventListener("focus", wake);
setInterval(() => { if (Date.now() - lastTick > 20000 && live) { live = false; drawHeader(); }
  if (!live && document.visibilityState === "visible" && !$("deckView").classList.contains("hide") && Date.now() - lastTry > 10000) connect();   // still red: try again every 10 s
  tickClock();
  const c = current(); if (Object.values(c.slots).includes("clock")) drawSlots(); }, 1000);

// ------------------------------------------------------------------ pairing + start
function show(id) { for (const v of ["pairView", "deckView"]) $(v).classList.toggle("hide", v !== id); }
async function start() {
  let me = {};
  try { me = await (await fetch("/api/me", {credentials: "same-origin"})).json(); } catch (e) {}
  if (me.paired) {
    $("devName").textContent = "ANY SCREEN // " + me.device;
    let fx = "";
    try { const j = await (await fetch("/api/layout", {credentials: "same-origin"})).json(); saved = j.layouts || {}; fx = String(j.effects || ""); } catch (e) { saved = {}; }
    await fxLoad(fx);
    cur = null; show("deckView"); applyFx(); drawLayout(); drawHeader(); tickClock(); connect();
  } else {
    show("pairView");
    const why = new URLSearchParams(location.search).get("pair");
    if (why) $("pairMsg").textContent = "PAIRING FAILED // " + why.toUpperCase();
    setTimeout(() => $("code").focus(), 100);
  }
}
$("pairBtn").onclick = async () => {
  const code = $("code").value.replace(/\D/g, "");
  if (code.length !== 6) { $("pairMsg").textContent = "THE CODE HAS 6 DIGITS"; return; }
  try { const r = await fetch("/api/pair", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({code}), credentials: "same-origin"});
    const j = await r.json().catch(() => ({}));
    if (r.ok) { history.replaceState(null, "", "/"); start(); } else $("pairMsg").textContent = String(j.error || "PAIRING FAILED").toUpperCase();
  } catch (e) { $("pairMsg").textContent = "NO CONNECTION TO THE BRIDGE"; }
};
$("code").addEventListener("input", () => { $("code").value = $("code").value.replace(/\D/g, "").slice(0, 6); if ($("code").value.length === 6) $("pairBtn").click(); });
$("editBtn").onclick = () => setEditing(true);
$("doneBtn").onclick = async () => { setEditing(false); await saveLayout(); };
$("undoBtn").onclick = () => { const u = undoStack.pop(); if (!u) return; const o = JSON.parse(u); o._o = orient(); cur = o; drawLayout(); };
$("resetBtn").onclick = () => { pushUndo(); const n = fillFor(defaultLayout()); n._o = orient(); cur = n; drawLayout(); };
$("fxChip").onclick = () => fxSet(FX[(FX.indexOf(fxGet()) + 1) % FX.length]);
wireKeys($("deck"));
let rz = 0;
$("main").addEventListener("scroll", updateMore, {passive: true});
addEventListener("resize", () => { clearTimeout(rz); rz = setTimeout(() => { if (!$("deckView").classList.contains("hide")) { const before = cur && cur._o; if (before !== orient()) { cur = null; } drawLayout(); } }, 150); });
start();
