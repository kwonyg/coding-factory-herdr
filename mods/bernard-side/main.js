// 코딩공장 사이드바: 생산 라인(스페이스) + 작업자 명단(에이전트)
import { View, div, image } from "gpui-kit";
import { h_flex, v_flex } from "gpui-base";
import { agents, checking, props, run, setAgentOrder, spaces, theme, window } from "herdr";
import { T } from "./i18n.js";

// 공장 모드와 같은 규칙으로 부하의 일 이름을 고른다
const clean = s => (s ?? "").replace(/^[^\p{L}\p{N}]+/u, "").trim();
function jobName(a) {
  if (a.pane_name) return a.pane_name;
  if (a.tab_name && !/^\d+$/.test(a.tab_name)) return a.tab_name;
  const t = clean(a.title);
  if (t && t !== a.program?.name && !/^[~/]/.test(t)) return t;
  return a.program?.name ?? T().job;
}

const HELMET = s => `mods/bernard-factory/art/helmet-${s}.png`;
const ORDER = ["blocked", "working", "done", "idle"];

function age(ms) {
  const m = Math.floor(ms / 60000);
  if (m < 1) return "<1m";
  if (m < 60) return `${m}m`;
  const h = Math.floor(m / 60);
  return h < 24 ? `${h}h` : `${Math.floor(h / 24)}d`;
}

export default class BernardSide extends View {
  init(_props, cx) {
    this.part = props()?.part ?? "roster";
    this.w = 280;
    this.idleOpen = localStorage.getItem("idle.open") !== "false";
    if (checking()) return;
    // 경과 시간 표시만 30초마다 새로 그린다
    cx.timer.every(30000, cx => { if (window()?.visible && agents().length) cx.notify(); });
  }

  color(t, status) {
    return status ? t[status] ?? t.dim : t.dim;
  }

  header(t) {
    return v_flex().size_full().justify_center().px(16).gap(2)
      .child(div().text_size(20).font_bold().text_color("#ff3df0").child(T().title))
      .child(div().text_size(10.5).text_color("#38e8ff").child(T().subtitle));
  }

  heading(t, text, count) {
    return h_flex().h(26).flex_none().px(16).items_center().gap(6).text_size(11.5).text_color(t.dim)
      .child(text).when(count !== undefined, el => el.child(div().opacity(0.8).child(String(count))));
  }

  row(t, a, now) {
    const blocked = a.status === "blocked";
    return h_flex().id(`crew-${a.address}`).mx(8).h(28).px(8).gap(8).rounded(7).flex_none().items_center()
      .when(blocked, el => el.bg("#3c0c28"))
      .when(a.focused && !blocked, el => el.bg(t.selected))
      .hover(el => el.bg(blocked ? "#4a1030" : t.hover)).cursor_pointer()
      .tooltip(`${a.space_name} · ${jobName(a)}`)
      .on_click(() => run("pane.focus", { pane: a.pane }))
      .child(image(HELMET(a.status)).w(16).h(14).flex_none())
      .child(h_flex().flex_1().min_w(0).gap(5).items_center()
        .child(div().flex_none().max_w(110).truncate().text_size(12.5).text_color(a.status === "idle" ? t.muted : t.foreground).child(a.space_name))
        .child(div().flex_1().min_w(0).truncate().text_size(12.5).text_color(t.dim).child(`· ${jobName(a)}`)))
      .child(div().flex_none().text_size(11).text_color(blocked ? t.blocked : t.dim).child(a.since ? age(now - a.since) : ""));
  }

  // 사이드바를 접었을 때: 안전모만 세로로
  rail(t, list) {
    return v_flex().size_full().items_center().gap(4).pt(8).children(list.map(a =>
      div().id(`crew-${a.address}`).p(4).rounded(6).hover(el => el.bg(t.hover)).cursor_pointer()
        .tooltip(`${a.space_name} · ${jobName(a)}`).on_click(() => run("pane.focus", { pane: a.pane }))
        .child(image(HELMET(a.status)).w(16).h(14))));
  }

  render(_cx) {
    const t = theme();
    const all = agents();
    const now = Date.now();
    const sorted = ORDER.flatMap(st => all.filter(a => a.status === st)
      .sort((x, y) => (y.since ?? 0) - (x.since ?? 0)));
    setAgentOrder(sorted.map(a => a.address));

    if (this.part === "header") {
      return div().id("bernard-head").size_full()
        .on_size_change((size, cx) => { if (size.width !== this.w) { this.w = size.width; cx.notify(); } })
        .when(this.w >= 160, el => el.child(this.header(t)));
    }
    const root = v_flex().id("bernard-side").size_full().min_h(0)
      .on_size_change((size, cx) => { if (size.width !== this.w) { this.w = size.width; cx.notify(); } });
    if (this.w < 160) return root.child(this.rail(t, sorted));

    const groups = ORDER.map(st => ({ st, crew: sorted.filter(a => a.status === st) })).filter(g => g.crew.length);
    const roster = groups.flatMap(({ st, crew }) => {
      const idle = st === "idle";
      const open = !idle || this.idleOpen;
      const head = h_flex().id(`group-${st}`).mt(6).h(24).px(16).gap(6).flex_none().items_center()
        .text_size(11).text_color(this.color(t, st))
        .child(div().font_medium().child(T().groups[st])).child(div().text_color(t.dim).child(String(crew.length)))
        .when(idle, el => el.cursor_pointer().child(div().flex_1()).child(div().text_color(t.dim).child(open ? T().collapse : T().expand))
          .on_click((_e, cx) => {
            this.idleOpen = !this.idleOpen;
            localStorage.setItem("idle.open", String(this.idleOpen));
            cx.notify();
          }));
      return [head, ...(open ? crew.map(a => this.row(t, a, now)) : [])];
    });

    return root.pt(6)
      .child(this.heading(t, T().roster, all.length))
      .child(v_flex().id("roster").flex_1().min_h(0).pb(8).overflow_y_scrollbar()
        .when(all.length === 0, el => el.child(div().px(16).pt(4).text_size(12).line_height("18px").text_color(t.dim)
          .child(T().empty)))
        .children(roster));
  }
}
