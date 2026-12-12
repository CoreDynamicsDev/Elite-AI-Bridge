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

// ------------------------------------------------------------------ modules
const MODULES = {
  ship: { name: "SHIP", sub: "HULL, FUEL, SHIELDS, LOADOUT", render(big) {
    const hull = num(S.hullPercent), fuel = num(S.fuelPercent);
    const lo = Array.isArray(S.shipLoadoutKey) ? S.shipLoadoutKey : [];
    return `<div class="big1">${up(S.shipName)}</div><div class="dim">${up(S.shipModel)}</div>
      <div style="margin-top:.4em" class="r"><span>HULL</span><span>${hull === null ? "-" : hull + "%"}</span></div>${seg(24, hull)}
      <div class="r"><span>FUEL</span><span>${fuel === null ? "-" : fuel + "%"}</span></div>${seg(24, fuel)}
      <div class="r"><span>SHIELDS</span><span>${up(S.shieldState)}</span></div>
      ${big && lo.length ? `<div class="lbl" style="margin-top:.4em">LOADOUT</div>` + lo.slice(0, 5).map(m =>
        `<div class="r"><span>${up(m.name)}</span><span class="dim">${up(m.rating)}${m.note ? " // " + up(m.note) : ""}</span></div>`).join("") : ""}
      <div class="gauges"><div class="g"><span class="lbl">CARGO</span>${num(S.cargoUsed) === null ? "-" : S.cargoUsed + " / " + val(S.cargoCapacity) + " T"}</div>
      <div class="g"><span class="lbl">FSD</span>${up(S.fsdState)}</div>
      <div class="g"><span class="lbl">GEAR</span><span class="${S.gearState === "DOWN" ? "amber" : ""}">${up(S.gearState)}</span></div>
      <div class="g"><span class="lbl">HARDPOINTS</span><span class="${S.hardpointsState === "DEPLOYED" ? "amber" : ""}">${up(S.hardpointsState)}</span></div></div>`; } },
  docking: { name: "DOCKING", sub: "STATE, STATION, SYSTEM", render() {
    return `<div class="lbl">GAME STATE</div><div class="big1 ${eliteOn() ? "" : "amber"}">${up(S.gameState)}</div>
      <div class="r" style="margin-top:.5em"><span>STATION</span><span>${up(S.station)}</span></div>
      <div class="r"><span>SYSTEM</span><span>${up(S.system)}</span></div>
      <div class="r"><span>CMDR</span><span>${up(S.commander)}</span></div>
      <div class="lbl" style="margin-top:.5em">LAST ACTION</div><div>${up(S.commandOutcome)}</div>`; } },
  nextjump: { name: "NEXT JUMP", sub: "STAR, SCOOP, ROUTE", render() {
    const cls = val(S.nextStarClass), scoop = S.nextStarScoopable;
    const jumps = num(S.routeJumps);
    return `<div class="lbl">NEXT JUMP</div>
      <div style="display:flex;align-items:center;gap:.6em;margin:.3em 0"><div class="badge ${scoop === false ? "a" : ""}">${esc(cls === "-" ? "?" : cls.slice(0, 2))}</div>
      <div style="min-width:0"><div class="big1" style="font-size:1.6em;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${up(S.nextStarSystem !== undefined ? S.nextStarSystem : S.fsdTarget)}</div>
      <div class="dim">${scoop === true ? "SCOOPABLE" : scoop === false ? "NO SCOOP" : "-"}</div></div></div>
      <div class="r"><span>DESTINATION</span><span>${up(S.destination)}</span></div>
      <div class="r"><span>JUMPS LEFT</span><span>${jumps === null ? "-" : jumps}</span></div>
      <div class="r"><span>FSD</span><span>${up(S.fsdState)}</span></div>`; } },
  route: { name: "ROUTE LIST", sub: "THE NEXT JUMPS", render() {
    const rows = Array.isArray(S.navRouteEntries) ? S.navRouteEntries : [];
    if (!rows.length) return `<div class="lbl">ROUTE</div><div class="dim" style="margin-top:.4em">NO ROUTE PLOTTED</div>`;
    return `<div class="lbl">ROUTE // ${up(S.destination)}</div><div class="list" style="margin-top:.3em">` + rows.slice(0, 9).map(r =>
      `<div class="r"><span>${r.kind === "CURRENT" ? "&gt; " : ""}${up(r.system)}</span><span class="${r.scoopable === false ? "amber" : "dim"}">${up(r.starClass)}${r.scoopable === false ? " // NO SCOOP" : ""}</span></div>`).join("") + "</div>"; } },
  threat: { name: "THREAT / TARGET", sub: "COMBAT READOUT", render() {
    const present = !!S.combatTargetPresent, hull = num(S.combatTargetHullPercent);
    return `<div class="lbl">COMBAT // ${up(S.combatState)}</div>
      <div class="big1" style="margin:.2em 0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${present ? up(S.combatTargetName) : "NO TARGET"}</div>
      ${present ? `<div class="r"><span>STATUS</span><span class="${/WANTED/.test(String(S.combatTargetLegal).toUpperCase()) ? "amber" : ""}">${up(S.combatTargetLegal)}</span></div>
      <div class="r"><span>BOUNTY</span><span>${up(S.combatTargetBounty)}</span></div>
      <div class="r"><span>HULL</span><span>${hull === null ? "-" : hull + "%"}</span></div>${seg(20, hull)}` : `<div class="dim">TARGET A SHIP TO SEE IT HERE</div>`}
      <div class="r"><span>FIRE GROUP</span><span>${up(S.combatFireGroup)}</span></div>`; } },
  pips: { name: "PIPS", sub: "SYS / ENG / WEP", render() {
    const p = pipsOf(S.pips);
    return `<div class="lbl">POWER DISTRIBUTOR</div>` + ["SYS", "ENG", "WEP"].map((n, i) =>
      `<div class="r" style="margin-top:.35em"><span>${n}</span><span>${p ? p[i] : "-"}</span></div>${seg(8, p ? p[i] / 4 * 100 : null)}`).join(""); } },
  clock: { name: "LED CLOCK", sub: "LOCAL TIME", render() {
    const d = new Date(), h = d.getHours() % 12 || 12, m = String(d.getMinutes()).padStart(2, "0"), sec = String(d.getSeconds()).padStart(2, "0");
    return `<div style="height:100%;display:flex;flex-direction:column;align-items:center;justify-content:center">
      <div class="led" style="font-size:2.6em">${h}:${m}:${sec}</div><div class="lbl" style="margin-top:.4em">LOCAL TIME // ${d.getHours() < 12 ? "AM" : "PM"}</div></div>`; } },
  events: { name: "EVENT LOG", sub: "LATEST GAME EVENTS", render() {
    const rows = Array.isArray(S.recentEvents) ? S.recentEvents : [];
    if (!rows.length) return `<div class="lbl">EVENT LOG</div><div class="dim" style="margin-top:.4em">NOTHING YET</div>`;
    return `<div class="lbl">EVENT LOG</div><div class="list" style="margin-top:.3em">` + rows.slice(0, 8).map(e =>
      `<div class="r"><span><span class="dim">${esc(val(e.time))}</span>&nbsp; ${up(e.event)}</span><span class="dim">${up(e.summary)}</span></div>`).join("") + "</div>"; } },
};

// ------------------------------------------------------------------ key banks
// [command, title, legend, opts]   opts: hold (press and hold), g2 (grey cap)
const BANKS = {
  flight:   { name: "FLIGHT", sub: "DOCK, LAUNCH, CLEAR + JUMP", keys: () => [
    ["dock", "DOCK", "REQUEST DOCKING"], ["launch", "LAUNCH", "TAKE OFF", {hold: 1}], ["clear", "CLEAR + JUMP", "EXIT + FSD"]] },
  services: { name: "STATION SERVICES / BOOST", sub: "DOCKED: REFUEL, REPAIR, REARM // IN SPACE: BOOST", keys: () => docked()
    ? [["station_refuel", "REFUEL", "FILL THE TANK", {g2: 1}], ["station_repair", "REPAIR", "HULL + MODULES", {g2: 1}], ["station_rearm", "REARM", "RESTOCK AMMO", {g2: 1}]]
    : [["deck_boost", "BOOST", supercruise() ? "SUPERCRUISE OVERCHARGE" : "ENGINE BOOST", {g2: 1}]] },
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
};
const DEFAULT_FILL = {
  simple:   {slots: {a: "ship"}, keys: ["flight", "services"]},
  split:    {slots: {a: "ship", b: "nextjump"}, keys: ["flight", "services"]},
  command:  {slots: {a: "ship", b: "nextjump", c: "events"}, keys: ["flight", "services"]},
  grid:     {slots: {a: "ship", b: "nextjump", c: "threat", d: "events"}, keys: ["flight", "combat"]},
  fulldeck: {slots: {a: "ship", b: "route", c: "threat"}, keys: ["flight", "services", "combat"]},
};
const orient = () => innerWidth >= innerHeight ? "landscape" : "portrait";
function defaultLayout() {
  const w = Math.max(innerWidth, innerHeight), fine = matchMedia("(pointer:fine)").matches;
  if (Math.min(innerWidth, innerHeight) < 600) return "simple";
  if (fine && innerWidth >= 1500) return "fulldeck";
  return "command";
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
  const c = current(), L = LAYOUTS[c.layout], t = orient() === "landscape" ? L.land : L.port, main = $("main");
  main.style.gridTemplateColumns = t.cols; main.style.gridTemplateRows = t.rows; main.style.gridTemplateAreas = t.areas.join(" ");
  main.innerHTML = L.slots.map(([id, size]) => `<div class="slot plate" data-slot="${id}" data-size="${size}" style="grid-area:${id}">
     <span class="scr s2"></span><span class="scr s4"></span><span class="dymo" id="lbl_${id}"></span><span class="tag">TAP TO CHANGE</span>
     <div class="crt" id="crt_${id}"></div></div>`).join("");
  for (const [id] of L.slots) main.querySelector(`[data-slot="${id}"]`).onclick = () => editing && pickModule(id);
  main.querySelectorAll(".slot").forEach(el => el.classList.toggle("edit-on", editing));
  sizeText(); drawSlots(); drawKeys();
  $("chips").innerHTML = Object.entries(LAYOUTS).map(([id, l], i) => `<span class="chip ${id === c.layout ? "on" : ""}" data-l="${id}">${i + 1} ${l.name}</span>`).join("");
  $("chips").querySelectorAll(".chip").forEach(ch => ch.onclick = () => { pushUndo(); const n = fillFor(ch.dataset.l); n._o = orient(); cur = n; drawLayout(); });
}
function sizeText() {             // text scales with the slot, so big screens get big readouts
  document.querySelectorAll(".slot").forEach(el => {
    const r = el.getBoundingClientRect(), big = el.dataset.size === "big";
    const fs = Math.max(14, Math.min(34, Math.min(r.width / (big ? 22 : 19), r.height / (big ? 15 : 12.5))));
    const crt = el.querySelector(".crt"); crt.dataset.fs = fs.toFixed(1); crt.style.setProperty("--fs", fs.toFixed(1) + "px");
  });
  const k = Math.max(.7, Math.min(1.3, innerWidth / 1500));
  document.documentElement.style.setProperty("--k", k.toFixed(2));
  document.documentElement.style.setProperty("--deckh", Math.round(Math.max(104, Math.min(170, innerHeight * .15))) + "px");
  document.documentElement.style.setProperty("--cancelw", Math.round(Math.max(130, Math.min(260, innerWidth * .13))) + "px");
}
function fit(crt) {                // shrink the text until the module fits its screen (never below 11 px)
  let fs = parseFloat(crt.style.getPropertyValue("--fs")) || 20, n = 0;
  while (crt.scrollHeight > crt.clientHeight + 1 && fs > 11 && n++ < 14) { fs *= 0.93; crt.style.setProperty("--fs", fs.toFixed(1) + "px"); }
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
  const [cmd, title, legend, o] = k, opts = o || {};
  return `<button class="key ${opts.g2 ? "g2" : ""} ${eliteOn() ? "lit" : ""}" data-cmd="${cmd}" ${opts.hold ? 'data-hold="1"' : ""}>
    <i></i>${opts.hold ? '<span class="hold">HOLD</span>' : ""}<b>${esc(title)}</b><small>${esc(legend)}</small><span class="fill"></span></button>`;
}
let keysSig = "";
function drawKeys(force) {
  const c = current(), n = LAYOUTS[c.layout].banks;
  const banks = c.keys.slice(0, n); while (banks.length < n) banks.push("");
  const sig = JSON.stringify([banks, docked(), supercruise(), eliteOn(), S.navHomeSystem, S.navBookmark1System, S.navBookmark2System, editing]);
  if (sig === keysSig && !force) return;
  keysSig = sig;
  $("banks").innerHTML = banks.map((b, i) => { const B = BANKS[b];
    return `<div class="bank" data-bank="${i}"><span class="bl">${B ? B.name : "EMPTY"}</span>${B ? B.keys().map(keyHtml).join("") : '<div class="dim" style="align-self:center;font-family:VT;font-size:18px;color:#9a9583">EMPTY // EDIT TO PICK KEYS</div>'}</div>`; }).join("");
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
async function send(cmdSpec, label) {
  const [command, arg] = cmdSpec.split(":");
  const body = {command}; if (arg) body.slot = arg;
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
      btn.onclick = e => { if (editing && btn.dataset.cmd !== "cancel") return; e.stopPropagation(); send(btn.dataset.cmd, label); };
    }
  });
}

// ------------------------------------------------------------------ edit mode
function pushUndo() { const c = current(); undoStack.push(JSON.stringify({layout: c.layout, slots: c.slots, keys: c.keys})); if (undoStack.length > 20) undoStack.shift(); }
function setEditing(on) {
  editing = on; $("editBar").classList.toggle("hide", !on); $("editBtn").classList.toggle("hide", on);
  drawLayout(); requestAnimationFrame(() => { sizeText(); drawSlots(); });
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
  $("lmpLink").className = "lamp " + (live ? "ok" : "bad");
  $("lmpElite").className = "lamp " + (eliteOn() ? "ok" : (S.connected ? "bad" : ""));
  $("stTop").textContent = live ? (eliteOn() ? up(S.gameState) + " // " + up(S.system) : (val(S.gameState) !== "-" ? up(S.gameState) : "ELITE NOT RUNNING")) : "RECONNECTING TO THE BRIDGE...";
  $("stBot").textContent = resultText || (live ? up(S.bridgeMessage) : "CHECK THE BRIDGE IS RUNNING AND ANY SCREEN IS ON");
  $("stBot").className = resultText ? resultCls : "";
  $("stTop").className = live && eliteOn() ? "" : "amber";
}
function tickClock() { const d = new Date(); $("clock").textContent = (d.getHours() % 12 || 12) + ":" + String(d.getMinutes()).padStart(2, "0"); }
function onState(s) { S = s || {}; lastTick = Date.now(); live = true; drawHeader(); drawSlots(); drawKeys(); watchOutcome(); }

let es = null, poll = 0;
function connect() {
  if (es) es.close(); clearInterval(poll);
  if (window.EventSource) {
    es = new EventSource("/api/live");
    es.onmessage = e => { try { onState(JSON.parse(e.data)); } catch (x) {} };
    es.addEventListener("unpaired", () => { es.close(); start(); });
    es.onerror = () => { live = false; drawHeader(); };
  } else {
    poll = setInterval(async () => { try { const r = await fetch("/api/state", {credentials: "same-origin"});
      if (r.status === 401) { clearInterval(poll); return start(); } onState((await r.json()).state); } catch (e) { live = false; drawHeader(); } }, 1000);
  }
}
setInterval(() => { if (Date.now() - lastTick > 20000 && live) { live = false; drawHeader(); } tickClock();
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
addEventListener("resize", () => { clearTimeout(rz); rz = setTimeout(() => { if (!$("deckView").classList.contains("hide")) { const before = cur && cur._o; if (before !== orient()) { cur = null; } drawLayout(); } }, 150); });
start();
