export const OTHER_OPTION = "อื่น ๆ" as const;

export const AMOUNT_PER_TIME_OPTIONS = [
  "1/2 เม็ด",
  "1 เม็ด",
  "2 เม็ด",
  "3 เม็ด",
  "1 แคปซูล",
  "2 แคปซูล",
  "5 mL",
  "10 mL",
  OTHER_OPTION,
] as const;

export const FREQUENCY_OPTIONS = [
  "วันละ 1 ครั้ง",
  "วันละ 2 ครั้ง",
  "วันละ 3 ครั้ง",
  "วันละ 4 ครั้ง",
  "ทุก 4 ชั่วโมง",
  "ทุก 6 ชั่วโมง",
  "ทุก 8 ชั่วโมง",
  "ก่อนนอน",
  "เมื่อมีอาการ",
  OTHER_OPTION,
] as const;

export const MEAL_INSTRUCTION_OPTIONS = [
  "ไม่ระบุ",
  "ก่อนอาหาร",
  "ก่อนอาหาร 30 นาที",
  "ก่อนอาหาร 1 ชั่วโมง",
  "หลังอาหาร",
  "หลังอาหารทันที",
  "พร้อมอาหาร",
  OTHER_OPTION,
] as const;

export type SelectChoice = {
  selected: string;
  custom: string;
};

function normalizeThaiDigits(value: string): string {
  return value.replace(/[๐-๙]/g, (digit) =>
    String("๐๑๒๓๔๕๖๗๘๙".indexOf(digit)),
  );
}

function normalizeOcrValue(value: string): string {
  return normalizeThaiDigits(value)
    .trim()
    .toLocaleLowerCase("th")
    .replace(/[.,]$/u, "")
    .replace(/\s+/g, " ");
}

function asChoice(
  rawValue: string,
  canonicalValue: string | undefined,
): SelectChoice {
  if (!rawValue.trim()) return { selected: "", custom: "" };
  if (canonicalValue) return { selected: canonicalValue, custom: "" };
  return { selected: OTHER_OPTION, custom: rawValue.trim() };
}

export function mapAmountPerTime(value: string): SelectChoice {
  const rawValue = value ?? "";
  let normalized = normalizeOcrValue(rawValue)
    .replace(/^ให้\s*/u, "")
    .replace(/^รับประทาน\s*/u, "")
    .replace(/^ครั้งละ\s*/u, "")
    .replace(/\s*\/\s*/g, "/")
    .replace(/\s*(?:มิลลิลิตร|มล\.?)$/u, " ml");

  const wordAliases: Record<string, string> = {
    "ครึ่งเม็ด": "1/2 เม็ด",
    "หนึ่งส่วนสองเม็ด": "1/2 เม็ด",
    "0.5 เม็ด": "1/2 เม็ด",
    "½ เม็ด": "1/2 เม็ด",
    "หนึ่งเม็ด": "1 เม็ด",
    "สองเม็ด": "2 เม็ด",
    "สามเม็ด": "3 เม็ด",
    "หนึ่งแคปซูล": "1 แคปซูล",
    "สองแคปซูล": "2 แคปซูล",
  };
  normalized = wordAliases[normalized] ?? normalized;

  const canonical = AMOUNT_PER_TIME_OPTIONS.find(
    (option) =>
      option !== OTHER_OPTION &&
      normalizeOcrValue(option).replace("ml", " ml") ===
        normalized.replace("ml", " ml"),
  );
  return asChoice(rawValue, canonical);
}

export function mapFrequency(value: string): SelectChoice {
  const rawValue = value ?? "";
  let normalized = normalizeOcrValue(rawValue)
    .replace(/^ให้\s*/u, "")
    .replace(/^รับประทาน\s*/u, "");

  const wordAliases: Record<string, string> = {
    "วันละหนึ่งครั้ง": "วันละ 1 ครั้ง",
    "วันละสองครั้ง": "วันละ 2 ครั้ง",
    "วันละสามครั้ง": "วันละ 3 ครั้ง",
    "วันละสี่ครั้ง": "วันละ 4 ครั้ง",
    "ทุกสี่ชั่วโมง": "ทุก 4 ชั่วโมง",
    "ทุกหกชั่วโมง": "ทุก 6 ชั่วโมง",
    "ทุกแปดชั่วโมง": "ทุก 8 ชั่วโมง",
  };
  normalized = wordAliases[normalized.replace(/\s+/g, "")] ?? normalized;

  const canonical = FREQUENCY_OPTIONS.find(
    (option) =>
      option !== OTHER_OPTION && normalizeOcrValue(option) === normalized,
  );
  return asChoice(rawValue, canonical);
}

export function resolveSelectChoice(choice: SelectChoice): string {
  return choice.selected === OTHER_OPTION
    ? choice.custom.trim()
    : choice.selected.trim();
}

export function splitFrequencyDetails(value: string): {
  frequency: string;
  mealInstruction: string;
} {
  const normalized = normalizeThaiDigits(value ?? "").replace(/\s+/g, " ").trim();
  const mealMatch = normalized.match(
    /((?:ก่อน|หลัง|พร้อม)\s*อาหาร(?:ทันที|\s*\d+(?:\.\d+)?\s*(?:นาที|ชั่วโมง))?)/u,
  );
  const remainingFrequency = mealMatch
    ? normalized.replace(mealMatch[0], "").replace(/\s+/g, " ").trim()
    : normalized;
  if (!mealMatch || !remainingFrequency) {
    return { frequency: normalized, mealInstruction: "" };
  }
  return {
    frequency: remainingFrequency,
    mealInstruction: mealMatch[1].trim(),
  };
}

export function mapMealInstruction(value: string): SelectChoice {
  const rawValue = value?.trim() ?? "";
  if (!rawValue) return { selected: "ไม่ระบุ", custom: "" };
  const canonical = MEAL_INSTRUCTION_OPTIONS.find(
    (option) =>
      option !== OTHER_OPTION && normalizeOcrValue(option) === normalizeOcrValue(rawValue),
  );
  return asChoice(rawValue, canonical);
}

export function combineFrequencyDetails(
  frequency: string,
  mealInstruction: string,
): string {
  const meal = mealInstruction === "ไม่ระบุ" ? "" : mealInstruction.trim();
  return [frequency.trim(), meal].filter(Boolean).join(" ");
}
