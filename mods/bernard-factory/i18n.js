// 코딩공장 공장 그림의 글자. 언어는 레이아웃 옵션 "language"(설정 > Look)에서 고른다.
// 새 언어를 넣으려면: 여기에 같은 키로 한 벌 추가하고, 레이아웃 옵션 choices 에 값을 더한다.
// art 는 그림 속 간판 글자 세트(art/bg-left-<art>.png). 그 언어 그림이 없으면 "en" 을 쓴다.
import { layoutOptions } from "herdr";

const TABLE = {
  ko: {
    art: "ko",
    chats: ["또 야근이야…", "사장님 기분 어때?", "자판기 또 고장남", "이번 PR 언제 끝나", "커피 한 잔 더?", "버그가 또 나왔대", "출고 몇 상자째야", "사장님 선글라스 새거래"],
    job: "작업",
    more: n => `+${n}명`,
    line: (name, status) => `${name} 라인 · ${status}`,
    helpers: n => `조수 ${n}명`,
    coffee: "☕ 정리 중",
    hired: "신입 입사!",
    quit: "퇴사합니다 📦",
    stamp: "출고", stampSize: 10,
    shippedToday: "오늘 출고",
    crates: n => `${n}상자`,
    wages: m => `인건비 ${m}`,
    moods: { furious: "폭발", grumpy: "언짢음", nervous: "초조", great: "최고", bored: "한가" },
    boss: (face, mood) => `사장님 ${face} ${mood}`,
    spent: m => `총지출 ${m}`,
    closed: "공장 문 닫힘",
    empty: "라인 대기 중 · 출근한 부하 없음",
    stopped: "라인 멈춤! 사장님 호출",
    running: "가동 중",
    resting: "휴식 중",
    marquee: "▶▶ 야근 수당 없음   ",
  },
  en: {
    art: "en",
    chats: ["Overtime again…", "How's the boss today?", "Vending machine's broken", "Will this PR ever end", "One more coffee?", "Another bug, they say", "How many crates now?", "Boss got new shades"],
    job: "job",
    more: n => `+${n}`,
    line: (name, status) => `${name} line · ${status}`,
    helpers: n => `${n} helper${n === 1 ? "" : "s"}`,
    coffee: "☕ compacting",
    hired: "New hire!",
    quit: "I quit 📦",
    stamp: "SHIP", stampSize: 7,
    shippedToday: "Shipped today",
    crates: n => `${n} crate${n === 1 ? "" : "s"}`,
    wages: m => `Wages ${m}`,
    moods: { furious: "Furious", grumpy: "Grumpy", nervous: "Nervous", great: "Great", bored: "Bored" },
    boss: (face, mood) => `Boss ${face} ${mood}`,
    spent: m => `Spent ${m}`,
    closed: "Factory closed",
    empty: "Line idle · nobody clocked in",
    stopped: "Line stopped! Boss needed",
    running: "Running",
    resting: "On break",
    marquee: "▶▶ NO OVERTIME PAY   ",
  },
};

// 지금 고른 언어의 글자 묶음 (모르는 언어면 영어)
export const T = () => TABLE[layoutOptions()?.language] ?? TABLE.en;
