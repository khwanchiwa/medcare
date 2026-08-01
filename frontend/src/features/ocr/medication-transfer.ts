import type { MedicineOcrResult } from "./api";

export const MEDICATION_OCR_STORAGE_KEY = "medcare_ocr_medication";

export type MedicationOcrTransfer = {
  name: string;
  dosage: string;
  quantity: string;
  frequency: string;
  times: string[];
  startDate: string;
  endDate: string;
  instructions: string;
};

export function createMedicationOcrTransfer(
  result: MedicineOcrResult,
): MedicationOcrTransfer {
  return {
    name: result.medicine_name,
    dosage: result.dosage,
    quantity: result.quantity,
    frequency: result.frequency,
    times: result.reminder_times,
    startDate: result.start_date,
    endDate: result.end_date,
    instructions: result.usage_instruction,
  };
}

export function readMedicationOcrTransfer(
  stored: string,
): MedicationOcrTransfer | null {
  const value = JSON.parse(stored) as Partial<MedicationOcrTransfer>;
  if (
    typeof value.name !== "string" ||
    typeof value.dosage !== "string" ||
    typeof value.quantity !== "string" ||
    typeof value.frequency !== "string" ||
    !Array.isArray(value.times) ||
    !value.times.every((time) => typeof time === "string") ||
    typeof value.startDate !== "string" ||
    typeof value.endDate !== "string" ||
    typeof value.instructions !== "string"
  ) {
    return null;
  }
  return value as MedicationOcrTransfer;
}
