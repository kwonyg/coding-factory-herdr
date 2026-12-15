// 코딩공장 사이드바 글자. 언어는 레이아웃 옵션 "language" 를 따른다 (모르는 언어면 영어).
// 새 언어: 같은 키로 한 벌 추가하고 레이아웃 옵션 choices 에 값을 더한다.
import { layoutOptions } from "herdr";

const TABLE = {
  ko: {
    title: "코딩공장",
    subtitle: "CODING FACTORY · 야간 근무",
    job: "작업",
    groups: { blocked: "라인 멈춤 — 사장님 호출", working: "작업 중", done: "출고 완료 — 확인 대기", idle: "휴게실 (자판기 앞)" },
    collapse: "접기", expand: "펼치기",
    roster: "작업자 명단",
    empty: "아직 출근한 부하가 없어요. 에이전트를 실행하면 공장에 나타나요.",
  },
  en: {
    title: "Coding Factory",
    subtitle: "NEON WORKS · NIGHT SHIFT",
    job: "job",
    groups: { blocked: "Line stopped — boss needed", working: "Working", done: "Shipped — awaiting review", idle: "Break room (vending machine)" },
    collapse: "Hide", expand: "Show",
    roster: "Crew",
    empty: "Nobody has clocked in yet. Start an agent and it shows up in the factory.",
  },
};

export const T = () => TABLE[layoutOptions()?.language] ?? TABLE.en;
