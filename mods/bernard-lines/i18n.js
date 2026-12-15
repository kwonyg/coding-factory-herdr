// 코딩공장 생산 라인 목록 글자. 언어는 레이아웃 옵션 "language" 를 따른다 (모르는 언어면 영어).
import { layoutOptions } from "herdr";

const TABLE = {
  ko: { lines: "생산 라인", newLine: "새 생산 라인" },
  en: { lines: "Lines", newLine: "New line" },
};

export const T = () => TABLE[layoutOptions()?.language] ?? TABLE.en;
