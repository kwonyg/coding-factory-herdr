// 코딩공장: 지금 보고 있는 스페이스의 에이전트를 공장 부하로 그린다.
// working → 라인에서 망치질·드릴질, blocked → 라인 멈춤 + 경광등, done → 트럭에 상자 싣기, idle → 휴게실
import { View, div, image } from "gpui-kit";
import { agents, checking, hc, panes, run, spaces, window } from "herdr";
import { T } from "./i18n.js";

const ART = "mods/bernard-factory/art";
const U = 2;                       // 아트 1픽셀 = 2pt
const H = 84, FLOOR = 64, BELT = 50, BELT_H = 17;
const CEIL = 6;                    // 위에 얹는 천장 높이(아트 px) → 전체 180pt
const LEFT_W = 168, RIGHT_W = 168, TILE = 48;
const TILES = [0, 3, 1, 2];        // 라인 벽 타일 순서 (환풍구, 창문, 포스터, 용광로)
const SLOT = 40;                   // 라인 작업자 간격(아트 px)

// 휴게실 자리 (아트 좌표, 왼쪽 구역 기준)
const IDLE_SPOTS = [
  { x: 46, y: FLOOR - 31, pose: "sit" }, { x: 60, y: FLOOR - 31, pose: "sit" },
  { x: 28, y: FLOOR - 20, pose: "can" }, { x: 80, y: FLOOR - 20, pose: "can" },
  { x: 108, y: FLOOR - 20, pose: "can" },
];
// 출고 자리 (오른쪽 구역 기준)
const DONE_SPOTS = [42, 26, 10, 120];
const POLL = 15000;                // 상태줄 읽는 주기(ms)
const VAULT_LIMIT = 30;            // 하루 비용 금고 한도($)
const AMBER = "#ffb347", RED = "#ff2a6d", LIME = "#c8ff3a", CYAN = "#38e8ff", PINK = "#ff3df0";

const px = n => n * U;
const sprite = (name, w, h) => image(`${ART}/${name}.png`).w(px(w)).h(px(h)).flex_none();
const at = (el, x, y) => el.absolute().left(px(x)).top(px(y));
const today = () => new Date().toISOString().slice(0, 10);
// 라인 동작: 망치질, 드릴질, 용접, 단말기 타이핑, 상자 나르기, 클립보드 점검 (그림 폭, 아트 px)
const TOOL_W = { hammer: 20, drill: 16, weld: 20, type: 22, carry: 14, clip: 16 };
const JOBS = Object.keys(TOOL_W);
const icon = (name, size = 14) => image(`${ART}/icon-${name}.png`).w(size).h(size).flex_none();
const money = n => `$${n >= 100 ? n.toFixed(0) : n.toFixed(2)}`;

// 에이전트 화면 맨 아래 상태줄을 읽는다. 못 읽은 값은 null.
// Claude: 🚀 이름 │ 🤖 모델 │ 🌿 브랜치 │ 💰 $비용 │ 📊 컨텍스트%
// Codex : 모델 추론 · 브랜치 · 12% used ...  (/statusline 으로 고른 항목이 ' · '로 이어진다, 비용 항목은 없다)
export function parseStatus(text) {
  const lines = (text ?? "").split("\n").map(l => l.trim()).filter(Boolean).slice(-6);
  // 창이 좁으면 Claude 상태줄이 두 줄로 접히므로 이어 붙여서 찾는다
  const m = lines.join(" ").match(/🤖\s*(.+?)\s*│\s*🌿\s*(.+?)\s*│\s*💰\s*\$([\d.]+)\s*│\s*📊\s*([\d.]+)%/u);
  if (m) return { model: m[1], branch: m[2], cost: Number(m[3]), ctx: Number(m[4]) };
  for (let i = lines.length - 1; i >= 0; i--) {
    const segs = lines[i].split(" · ").map(x => x.trim());
    const mi = segs.findIndex(x => /^(gpt|codex|o\d)[\w.-]*/i.test(x));
    if (mi < 0) continue;
    const st = { model: segs[mi], branch: null, cost: null, ctx: null };
    segs.forEach((x, j) => {
      if (j === mi || /limit|5h|week|month|year|annual|token/i.test(x)) return;
      const used = x.match(/([\d.]+)%\s*(?:context\s*)?used/i);
      const left = x.match(/([\d.]+)%\s*(?:context\s*)?left/i);
      if (used) st.ctx = Number(used[1]);
      else if (left) st.ctx = 100 - Number(left[1]);
      else if (!st.branch && !/[%\s]|^[~/]/.test(x)) st.branch = x;
    });
    return st;
  }
  return null;
}

// 사이드바와 같은 규칙으로 부하의 일 이름을 고른다
const clean = s => (s ?? "").replace(/^[^\p{L}\p{N}]+/u, "").trim();
export function jobName(a) {
  if (a.pane_name) return a.pane_name;
  if (a.tab_name && !/^\d+$/.test(a.tab_name)) return a.tab_name;
  const t = clean(a.title);
  if (t && t !== a.program?.name && !/^[~/]/.test(t)) return t;
  return a.program?.name ?? T().job;
}

// Claude Code 화면 아래 '← N agents' 줄에서 지금 돌고 있는 하위 에이전트 수를 읽는다
export function parseHelpers(text) {
  const tail = (text ?? "").split("\n").slice(-8).join(" ");
  const m = tail.match(/←\s*(\d+)\s*agents?\b/);
  return m ? Number(m[1]) : 0;
}

export default class Factory extends View {
  init(_props, cx) {
    this.w = 1000;
    this.prev = new Map();         // 주소 → 이전 상태 (출고 집계용)
    this.truckAway = false;
    this.shipped = this.loadShipped();
    this.stats = new Map();        // 주소 → 상태줄 { model, branch, cost, ctx }
    this.helpers = new Map();      // 주소 → 조수(하위 에이전트) 수
    this.seats = new Map();        // 주소 → 라인 자리 번호 (라인에 있는 동안 고정)
    this.jobs = new Map();         // 주소 → 맡은 동작 (자리 잡을 때 무작위)
    this.slots = 1;
    this.compact = new Map();      // 주소 → compact 커피 끝나는 시각
    this.stamps = new Map();       // 주소 → 출고 도장 끝나는 시각
    this.hires = new Map();        // 주소 → 입사 연출 시작 시각
    this.leavers = [];             // 퇴사 연출 { id, space, start }
    this.vault = this.loadVault();
    this.chat = 0;
    this.lastChat = Date.now();
    this.hour = new Date().getHours();
    this.born = Date.now();
    if (checking()) return;
    cx.timer.after(800, cx => this.poll(cx));
    cx.timer.every(POLL, cx => this.poll(cx));
    // 잠깐 뜨는 연출(도장·입사·퇴사·커피·잡담)과 야근 시간 변화를 1초마다 정리한다
    cx.timer.every(1000, cx => {
      if (!window()?.visible) return;
      const now = Date.now();
      let changed = false;
      for (const m of [this.compact, this.stamps]) {
        for (const [k, until] of m) if (until <= now) { m.delete(k); changed = true; }
      }
      for (const [k, start] of this.hires) {
        if (now - start > 5000) { this.hires.delete(k); changed = true; } else if (now - start < 2500) changed = true;
      }
      const left = this.leavers.filter(l => now - l.start < 5000);
      if (left.length !== this.leavers.length || left.some(l => now - l.start < 2500)) changed = true;
      this.leavers = left;
      if (this.talking && now - this.lastChat > 6000) { this.chat += 1; this.lastChat = now; changed = true; }
      const h = new Date().getHours();
      if (h !== this.hour) { this.hour = h; changed = true; }
      if (changed) cx.notify();
    });
  }

  // 빈 자리 중 하나를 무작위로 고른다 (없으면 0)
  freeSeat() {
    const used = new Set(this.seats.values());
    const free = [];
    for (let s = 0; s < this.slots; s++) if (!used.has(s)) free.push(s);
    return free.length ? free[Math.floor(Math.random() * free.length)] : 0;
  }

  loadShipped() {
    try {
      const v = JSON.parse(localStorage.getItem("shipped") ?? "{}");
      return v.day === today() ? v : { day: today(), n: 0 };
    } catch { return { day: today(), n: 0 }; }
  }

  loadVault() {
    try {
      const v = JSON.parse(localStorage.getItem("spend") ?? "{}");
      if (v.day === today()) return v;
    } catch {}
    return { day: today(), base: {}, top: {} };
  }

  // 오늘 처음 본 비용을 기준점으로 잡고, 그 뒤로 가장 많이 늘어난 만큼만 총지출에 더한다.
  // 값이 내려가면(새 세션이거나 화면에 남은 옛 상태줄) 무시해서 같은 돈이 두 번 세지지 않게 한다.
  noteCost(addr, cost) {
    if (this.vault.day !== today()) this.vault = { day: today(), base: {}, top: {} };
    const v = this.vault;
    if (!(addr in v.base)) v.base[addr] = cost;
    v.top[addr] = Math.max(v.top[addr] ?? cost, cost);
    localStorage.setItem("spend", JSON.stringify(v));
  }

  vaultTotal() {
    const v = this.vault;
    if (v.day !== today()) return 0;
    return Object.keys(v.top).reduce((n, k) => n + Math.max(0, v.top[k] - (v.base[k] ?? 0)), 0);
  }

  // 에이전트 화면 맨 아래 상태줄을 hc read로 읽어 온다 (화면에 그리는 데만 쓴다)
  poll(cx) {
    if (this.polling || !window()?.visible) return;
    const list = agents().filter(a => a.status === "working" || a.status === "blocked" || !this.stats.has(a.address)).slice(0, 12);
    if (!list.length) return;
    this.polling = true;
    cx.spawn(async cx => {
      let changed = false;
      try {
        for (const a of list) {
          const r = await hc(["read", a.address, "--lines", "12"]).catch(() => null);
          const st = r && r.code === 0 ? parseStatus(r.stdout) : null;
          const n = r && r.code === 0 ? parseHelpers(r.stdout) : 0;
          if ((this.helpers.get(a.address) ?? 0) !== n) changed = true;
          if (n) this.helpers.set(a.address, n); else this.helpers.delete(a.address);
          if (!st) continue;
          const old = this.stats.get(a.address);
          if (!old || old.ctx !== st.ctx || old.cost !== st.cost || old.model !== st.model || old.branch !== st.branch) changed = true;
          if (old?.ctx != null && st.ctx != null && old.ctx - st.ctx >= 25) this.compact.set(a.address, Date.now() + 20000);
          this.stats.set(a.address, st);
          if (st.cost != null) this.noteCost(a.address, st.cost);
        }
      } finally {
        this.polling = false;
      }
      if (changed) cx.notify();
    });
  }

  // done으로 바뀐 부하가 있으면 오늘 출고 +1, 트럭이 잠깐 떠났다 돌아온다
  track(list, cx) {
    let shippedNow = 0;
    const now = Date.now();
    const settled = this.prev.size > 0 && now - this.born > 5000;
    const seen = new Set();
    for (const a of list) {
      seen.add(a.address);
      const before = this.prev.get(a.address);
      if (!before && settled && !checking()) this.hires.set(a.address, now);
      if (a.status === "done" && before && before.status !== "done") {
        shippedNow += 1;
        this.stamps.set(a.address, now + 2600);
      }
      this.prev.set(a.address, { status: a.status, space: a.space });
    }
    for (const [k, v] of this.prev) {
      if (seen.has(k)) continue;
      if (settled && !checking()) this.leavers.push({ id: `${k}-${now}`, space: v.space, start: now });
      this.prev.delete(k);
      this.stats.delete(k);
      this.helpers.delete(k);
    }
    if (!shippedNow || checking()) return;
    if (this.shipped.day !== today()) this.shipped = { day: today(), n: 0 };
    this.shipped.n += shippedNow;
    localStorage.setItem("shipped", JSON.stringify(this.shipped));
    this.truckAway = true;
    cx.timer.after(2600, cx => { this.truckAway = false; cx.notify(); });
  }

  focus(a, el) {
    return el.id(`wk-${a.address}`).cursor_pointer().tooltip(`${jobName(a)} · ${a.space_name}`)
      .on_click(() => run("pane.focus", { pane: a.pane }));
  }

  label(a, x, y, w, color) {
    return at(div(), x, y).w(px(w)).flex().justify_center()
      .child(div().max_w(px(w)).px(5).py(1).rounded(4).bg("#07080fcc").text_size(10).line_height("13px")
        .text_color(color).truncate().child(jobName(a)));
  }

  // 이름표 아래: 컨텍스트 게이지 + 비용
  meter(a, x, y, w) {
    const st = this.stats.get(a.address);
    if (!st || (st.ctx == null && st.cost == null)) return null;
    const c = st.ctx == null ? CYAN : st.ctx < 60 ? CYAN : st.ctx < 85 ? AMBER : RED;
    return at(div(), x, y).w(px(w)).flex().flex_col().items_center().gap(1)
      .when(st.ctx != null, el => el.child(div().flex().items_center().gap(3).px(3).rounded(3).bg("#07080fcc")
        .child(icon("ctx", 10))
        .child(div().w(30).h(6).border(1).border_color("#46506e").bg("#07080f")
          .child(div().h_full().w(Math.max(1, Math.round(28 * Math.min(100, st.ctx) / 100))).bg(c)))
        .child(div().text_size(9).line_height("11px").text_color(c).child(`${Math.round(st.ctx)}%`))))
      .when(st.cost != null, el => el.child(div().flex().items_center().gap(3).px(3).rounded(3).bg("#07080fcc")
        .child(icon("cost", 10))
        .child(div().text_size(9).line_height("11px").text_color(LIME).child(money(st.cost ?? 0)))));
  }

  // 라인 작업자 (벨트 뒤) + 벨트 + 흘러가는 부품 + 경광등
  line(mw, list) {
    const els = [];
    for (let i = 0; i * TILE < mw; i++) {
      els.push(at(sprite(`bg-mid-${TILES[i % TILES.length]}`, TILE, H), i * TILE, 0));
    }
    const slots = Math.max(1, Math.floor((mw - 20) / SLOT));
    const shown = list.slice(0, slots);
    const extra = list.length - shown.length;
    const wy = BELT - 20;
    const front = [];
    // 자리와 동작: 라인에 올 때 빈 칸과 동작을 무작위로 정하고, 라인을 떠날 때까지 그대로 둔다
    this.slots = slots;
    const here = new Set(shown.map(a => a.address));
    for (const [k, s] of this.seats) if (!here.has(k) || s >= slots) { this.seats.delete(k); this.jobs.delete(k); }
    for (const a of shown) {
      if (!this.seats.has(a.address)) this.seats.set(a.address, this.freeSeat());
      if (!this.jobs.has(a.address)) this.jobs.set(a.address, JOBS[Math.floor(Math.random() * JOBS.length)]);
    }
    shown.forEach((a, i) => {
      const x = 0;
      const back = [], fore = [];
      // 부하의 모든 그림을 자리 묶음 두 개(벨트 뒤/앞)에 담아 left 만 바꿔 함께 걸어가게 한다
      const seat = () => {
        const left = px(20 + this.seats.get(a.address) * SLOT);
        const group = (id, kids) => div().id(id).absolute().left(left).top(0).w(px(SLOT)).h(px(H))
          .children(kids.filter(Boolean));
        els.push(group(`seat-${a.address}`, back));
        front.push(group(`seat-f-${a.address}`, fore));
      };
      if (a.status === "blocked") {
        back.push(at(sprite("glow-red", 40, 24), x - 13, 2).when(this.live, e => e.loop("opacity", { from: 0.15, to: 1, period: 700 })));
        back.push(at(sprite("beacon", 7, 7), x + 3, 9));
        back.push(this.focus(a, at(sprite("wk-blocked", 14, 24), x, wy).when(this.live, e => e.loop("top", { from: px(wy), to: px(wy - 1), period: 500 }))));
        fore.push(at(sprite("bubble", 9, 10), x + 14, wy - 10).when(this.live, e => e.loop("top", { from: px(wy - 10), to: px(wy - 12), period: 800 })));
        fore.push(this.label(a, x - 13, BELT + 13, 40, "#ff6a94"));
        fore.push(this.meter(a, x - 13, BELT + 20, 40));
        return seat();
      }
      // 망치질/드릴질 2프레임: 위 프레임을 극단적인 투명도 루프로 깜빡여 프레임 전환처럼 보이게 한다
      const tool = this.jobs.get(a.address);
      const w = TOOL_W[tool];
      const ctx = this.stats.get(a.address)?.ctx ?? 0;
      // 지친 부하(80%↑)는 땀을 흘리고, 감시당하는 부하(90%↑)는 망치질이 빨라진다
      const period = ctx >= 90 ? 260 : 520 + (i % 3) * 70;
      if (ctx >= 90) {
        back.push(at(div(), x + 6, -8).w(px(1)).h(px(wy + 8)).bg(RED).when(this.live, e => e.loop("opacity", { from: 0.35, to: 0.9, period: 400 })));
        fore.push(at(div(), x + 1, wy - 3).size(px(12)).rounded_full().border(1).border_color(RED)
          .when(this.live, e => e.loop("opacity", { from: 0.4, to: 1, period: 400 })));
      }
      if (ctx >= 80) {
        fore.push(at(div(), x + 13, wy + 3).w(px(2)).h(px(3)).rounded(2).bg("#78c8ff")
          .when(this.live, e => e.loop("top", { from: px(wy + 2), to: px(wy + 7), period: 900 })));
      }
      // 상자 나르는 부하는 자기 자리 주변을 오가며 나른다
      const walk = tool === "carry" && this.live;
      back.push(this.focus(a, div()).absolute().left(px(x)).top(px(wy)).w(px(w)).h(px(24))
        .when(walk, e => e.loop("left", { from: px(x - 8), to: px(x + 12), period: 2600 }))
        .child(at(sprite(`wk-${tool}-a`, w, 24), 0, 0).when(this.live, e => e.loop("opacity", { from: 5, to: -4, period })))
        .child(at(sprite(`wk-${tool}-b`, w, 24), 0, 0).opacity(this.live ? 1 : 0).when(this.live, e => e.loop("opacity", { from: -4, to: 5, period }))));
      const helpers = this.helpers.get(a.address) ?? 0;
      for (let h = 0; h < Math.min(2, helpers); h++) {
        back.push(at(sprite("wk-helper", 12, 16), x + w - 2 + h * 9, wy + 3));
      }
      if (helpers > 2) {
        fore.push(at(div(), x + w + 14, wy + 2).px(3).rounded(3).bg("#07080fdd").border(1).border_color(AMBER)
          .text_size(9).line_height("11px").text_color(AMBER).child(`+${helpers - 2}`));
      }
      if (tool === "drill") {
        fore.push(at(sprite("sparks", 9, 6), x + 3, BELT - 6).when(this.live, e => e.loop("opacity", { from: -3, to: 4, period: 260 })));
      }
      if (tool === "weld") {
        // 용접 불빛: 토치 끝에서 푸른 빛과 불꽃이 깜빡인다
        back.push(at(div(), x + 14, wy + 16).size(px(9)).rounded_full().bg("#9ff4ff66").when(this.live, e => e.loop("opacity", { from: 0.1, to: 0.9, period: 180 })));
        fore.push(at(sprite("sparks", 9, 6), x + 14, wy + 20).when(this.live, e => e.loop("opacity", { from: -3, to: 4, period: 200 })));
      }
      fore.push(this.label(a, x - 13, BELT + 13, 40, "#bfefff"));
      fore.push(this.meter(a, x - 13, BELT + 20, 40));
      seat();
    });
    for (let i = 0; i * TILE < mw; i++) els.push(at(sprite("belt", TILE, BELT_H), i * TILE, BELT));
    // 흘러가는 부품: 같은 간격(40)의 부품 줄 두 개를 반 칸(20) 어긋나게 두고 번갈아 보여
    // 앞으로 한 칸씩 가는 것처럼 보이게 한다. 스크립트가 다시 그리지 않아도 네이티브로 돈다.
    const flow = this.running && this.live;
    for (const [n, off] of [[0, 0], [1, 20]]) {
      const parts = [];
      for (let x = off - 16; x < mw + 4; x += 40) parts.push(at(sprite("part", 14, 10), x, 0));
      let strip = at(div(), 0, BELT - 9).w(px(mw)).h(px(10)).children(parts);
      if (n === 1) strip = strip.opacity(0);   // 멈춰 있을 땐 첫 줄만 보인다
      if (flow) strip = strip.loop("opacity", n === 0 ? { from: 5, to: -4, period: 3000 } : { from: -4, to: 5, period: 3000 });
      els.push(strip);
    }
    els.push(...front.filter(Boolean));
    if (extra > 0) {
      els.push(at(div(), mw - 30, 18).px(6).py(2).rounded(5).bg("#07080fdd").border(1).border_color("#38e8ff66")
        .text_size(11).text_color("#38e8ff").child(T().more(extra)));
    }
    return els;
  }

  // 전광판: 지금 보는 에이전트의 상태줄
  board(sp, status, statusColor, blocked, who) {
    const st = who ? this.stats.get(who.address) : null;
    const item = (name, text, color) => div().flex().items_center().gap(4)
      .child(icon(name, 12)).child(div().text_size(10).line_height("12px").text_color(color).child(text));
    const sep = () => div().w(1).h(10).bg("#ffb34755");
    let row = div().flex().items_center().gap(6).px(6).py(2).rounded(4).bg("#05060cee").border(1).border_color(AMBER)
      .child(div().flex().items_center().gap(4)
        .child(icon("rocket", 12))
        .child(div().size(6).rounded_full().bg(statusColor).when(blocked, el => el.when(this.live, e => e.loop("opacity", { from: 0.2, to: 1, period: 600 }))))
        .child(div().text_size(10).line_height("12px").text_color(statusColor).child(T().line(sp?.name ?? "", status))));
    if (st) {
      row = row.child(sep()).child(item("model", st.model, AMBER));
      if (st.branch) row = row.child(sep()).child(item("branch", st.branch, "#7dff8a"));
      if (st.cost != null) row = row.child(sep()).child(item("cost", money(st.cost), LIME));
      if (st.ctx != null) row = row.child(sep()).child(item("ctx", `${Math.round(st.ctx)}%`, "#ff7af6"));
    }
    const helpers = who ? this.helpers.get(who.address) ?? 0 : 0;
    if (helpers) row = row.child(sep()).child(div().text_size(10).line_height("12px").text_color(AMBER).child(T().helpers(helpers)));
    return row;
  }

  bubble(x, y, text, color = "#e6ecff") {
    return at(div(), x, y).px(5).py(1).rounded(5).bg("#10122ef0").border(1).border_color(color)
      .text_size(9).line_height("12px").text_color(color).whitespace_nowrap().child(text);
  }

  render(_cx) {
    const now = Date.now();
    this.live = !panes().some(p => p.focused && (p.scroll?.from_bottom ?? 0) > 0);
    const sp = spaces().find(s => s.active);
    const all = agents();
    const list = sp ? all.filter(a => a.space === sp.id) : [];
    this.track(all, _cx);
    const coffee = a => a.status === "working" && this.compact.has(a.address);
    const lineCrew = list.filter(a => (a.status === "working" && !coffee(a)) || a.status === "blocked");
    const blocked = list.some(a => a.status === "blocked");
    this.running = !blocked && lineCrew.some(a => a.status === "working");
    const resting = list.filter(a => a.status === "idle");
    const breakRoom = [...list.filter(coffee), ...resting];
    const done = list.filter(a => a.status === "done");
    const stats = list.map(a => this.stats.get(a.address)).filter(Boolean);
    const paid = stats.filter(st => st.cost != null);
    const wages = paid.reduce((n, st) => n + st.cost, 0);
    const tired = stats.some(st => (st.ctx ?? 0) >= 85);
    const vault = this.vaultTotal();
    const broke = vault >= VAULT_LIMIT;
    const night = this.hour >= 19 || this.hour < 6;

    const W = Math.max(LEFT_W + RIGHT_W + TILE, Math.floor(this.w / U));
    const mw = W - LEFT_W - RIGHT_W;
    const R = LEFT_W + mw;

    // 휴게실: compact 중인 부하가 먼저 커피 마시러 오고, 나머지는 쉬는 부하
    const left = [at(sprite(`bg-left-${T().art}`, LEFT_W, H), 0, 0)];
    const talkers = [];
    breakRoom.slice(0, IDLE_SPOTS.length).forEach((a, i) => {
      const s = IDLE_SPOTS[i];
      left.push(this.focus(a, at(sprite(s.pose === "sit" ? "wk-idle-sit" : "wk-idle-can", 14, 24), s.x, s.y)));
      if (coffee(a)) {
        left.push(this.bubble(s.x - 8, s.y - 9, T().coffee, AMBER));
        return;
      }
      talkers.push(s);
      if (s.pose === "sit") {
        left.push(at(sprite("zzz", 4, 4), s.x + 12, s.y - 6).when(this.live, e => e.loop("opacity", { from: 0, to: 1, period: 1800 + i * 200 })));
      }
    });
    // 휴게실 잡담: 쉬는 부하가 둘 이상이면 번갈아 한마디
    this.talking = talkers.length >= 2;
    if (this.talking) {
      const s = talkers[this.chat % talkers.length];
      left.push(this.bubble(Math.max(0, s.x - 14), s.y - 9, T().chats[this.chat % T().chats.length]));
    }
    // 입사: 왼쪽 끝에서 걸어 들어온다 / 퇴사: 상자를 들고 왼쪽으로 나간다
    const hires = list.filter(a => this.hires.has(a.address));
    hires.slice(0, 2).forEach((a, i) => {
      const arrived = now - this.hires.get(a.address) > 900;
      left.push(div().id(`hire-${a.address}`).absolute().left(px(arrived ? 4 + i * 16 : -16)).top(px(FLOOR - 24))
        .transition("left", { duration: 1600, easing: "ease-out" })
        .child(sprite("wk-idle-can", 14, 24)));
      if (arrived) left.push(this.bubble(2 + i * 16, FLOOR - 34, T().hired, LIME));
    });
    this.leavers.filter(l => l.space === sp?.id).slice(0, 2).forEach((l, i) => {
      const gone = now - l.start > 900;
      left.push(div().id(`bye-${l.id}`).absolute().left(px(gone ? -20 : 100 - i * 18)).top(px(FLOOR - 24))
        .transition("left", { duration: 3200, easing: "linear" })
        .child(sprite("wk-done", 14, 24)));
      if (!gone) left.push(this.bubble(86 - i * 18, FLOOR - 34, T().quit, "#a0aac8"));
    });

    const right = [at(sprite(`bg-right-${T().art}`, RIGHT_W, H), 0, 0)];
    right.push(at(sprite("truck", 40, 24), 66, FLOOR - 24)
      .opacity(this.truckAway ? 0 : 1).transition("opacity", { duration: 700 }).id("truck"));
    right.push(at(sprite("glow-tail", 16, 10), 62, FLOOR - 11).opacity(this.truckAway ? 0 : 1)
      .when(this.live, e => e.loop("opacity", { from: 0.4, to: 1, period: 1600 })));
    right.push(at(sprite("glow-tail", 16, 10), 90, FLOOR - 11).opacity(this.truckAway ? 0 : 1)
      .when(this.live, e => e.loop("opacity", { from: 0.4, to: 1, period: 1600 })));
    right.push(at(sprite("boss", 18, 18), 130, 7).when(this.live, e => e.loop("top", { from: px(7), to: px(6), period: 2600 })));
    if (blocked) {
      right.push(at(sprite("bubble", 9, 10), 146, 1).when(this.live, e => e.loop("opacity", { from: 0.3, to: 1, period: 600 })));
    }
    done.slice(0, DONE_SPOTS.length).forEach((a, i) => {
      const x = DONE_SPOTS[i];
      right.push(this.focus(a, at(sprite("wk-done", 14, 24), x, FLOOR - 14).when(this.live, e => e.loop("top", { from: px(FLOOR - 14), to: px(FLOOR - 15), period: 900 + i * 90 }))));
      // 방금 끝난 부하에게 쾅 찍히는 출고 도장
      if (this.stamps.has(a.address)) {
        right.push(at(div(), x - 4, FLOOR - 30).size(px(22)).rounded_full().border(2).border_color(LIME).bg("#0a1a0ccc")
          .flex().flex_col().items_center().justify_center()
          .child(div().text_size(T().stampSize).line_height("11px").font_bold().text_color(LIME).child(T().stamp))
          .child(div().text_size(10).line_height("11px").font_bold().text_color(LIME).child("✓")));
      }
    });
    // 오늘 출고 카운터 + 이 라인 인건비
    right.push(at(div(), 14, 29).px(5).py(2).rounded(4).bg("#07120ccc").border(1).border_color("#c8ff3a55")
      .flex().flex_col().items_center()
      .child(div().text_size(9).line_height("11px").text_color("#9adf6a").child(T().shippedToday))
      .child(div().text_size(13).line_height("15px").font_semibold().text_color(LIME).child(T().crates(this.shipped.day === today() ? this.shipped.n : 0)))
      .when(paid.length > 0, el => el.child(div().flex().items_center().gap(3)
        .child(icon("cost", 10)).child(div().text_size(9).line_height("11px").text_color(LIME).child(T().wages(money(wages)))))));
    // 사장님 기분
    const M = T().moods;
    const mood = blocked ? ["😡", M.furious, RED] : broke ? ["💸", M.grumpy, AMBER] : tired ? ["😰", M.nervous, AMBER]
      : this.running ? ["😎", M.great, PINK] : ["😴", M.bored, "#9aa6c8"];
    right.push(at(div(), 112, 27).px(4).rounded(4).bg("#10081ce8").border(1).border_color(mood[2])
      .text_size(9).line_height("13px").text_color(mood[2]).whitespace_nowrap().child(T().boss(mood[0], mood[1])));
    // 오늘 총지출
    const fill = Math.min(1, vault / VAULT_LIMIT);
    right.push(at(div(), 112, 36).px(4).py(1).rounded(4).bg("#181206ee").border(1).border_color(broke ? RED : "#ffd23f")
      .when(broke, el => el.when(this.live, e => e.loop("opacity", { from: 0.55, to: 1, period: 500 })))
      .flex().flex_col().gap(1)
      .child(div().flex().items_center().gap(3).child(icon("cost", 10))
        .child(div().text_size(9).line_height("11px").text_color(broke ? RED : "#ffe278").child(T().spent(money(vault)))))
      .child(div().w(46).h(4).bg("#07080f").border(1).border_color("#8a6a1a")
        .child(div().h_full().w(Math.max(1, Math.round(44 * fill))).bg(broke ? RED : AMBER))));

    const status = !sp ? T().closed : list.length === 0 ? T().empty
      : blocked ? T().stopped : this.running ? T().running : T().resting;
    const statusColor = blocked ? RED : this.running ? CYAN : "#9aa6c8";
    const who = list.find(a => a.focused) ?? lineCrew[0] ?? list[0];

    const ceiling = [];
    for (let i = 0; i * TILE < W; i++) ceiling.push(at(sprite("ceiling", TILE, CEIL), i * TILE, 0));

    return div().id("factory-root").size_full().relative().overflow_hidden().bg("#07080f")
      .on_size_change((size, cx) => { this.w = size.width; cx.notify(); })
      .child(div().absolute().left(0).top(0).w(px(W)).h(px(CEIL)).children(ceiling))
      .child(div().absolute().left(0).top(px(CEIL)).w(px(W)).h(px(H))
        .child(div().absolute().left(0).top(0).w(px(LEFT_W)).h(px(H)).children(left))
        .child(div().absolute().left(px(LEFT_W)).top(0).w(px(mw)).h(px(H)).overflow_hidden().children(this.line(mw, lineCrew)))
        .child(div().absolute().left(px(R)).top(0).w(px(RIGHT_W)).h(px(H)).children(right))
        // 야근 조명: 저녁 7시 이후엔 공장 전체가 보랏빛으로 어두워진다
        .when(night, el => el.child(div().absolute().left(0).top(0).w(px(W)).h(px(H)).bg("#2a0a4630")))
        .child(at(this.board(sp, status, statusColor, blocked, who), LEFT_W + 4, 1))
        // 자정이 넘으면 전광판 아래로 '야근 수당 없음' 띠가 흐른다
        .when(this.hour < 6, el => el.child(at(div(), LEFT_W + 4, 11).w(px(150)).h(px(8)).overflow_hidden().rounded(4)
          .bg("#05060cee").border(1).border_color(PINK)
          .child(div().absolute().top(1).left(0).whitespace_nowrap().text_size(10).line_height("12px").text_color(PINK)
            .when(this.live, e => e.loop("left", { from: 0, to: -px(60), period: 6000, easing: "linear" }))
            .child(T().marquee.repeat(4))))));
  }
}
