import type { AppointmentOcrResult } from "./api";

export const APPOINTMENT_OCR_STORAGE_KEY = "medcare_ocr_appointment";

export type AppointmentOcrTransfer = {
  appointment_date: string;
  appointment_time: string;
  preparation_instruction: string;
};

export function createAppointmentOcrTransfer(
  result: AppointmentOcrResult,
  appointmentDate: string,
  appointmentTime: string,
): AppointmentOcrTransfer {
  return {
    appointment_date: appointmentDate,
    appointment_time: appointmentTime,
    preparation_instruction: result.preparation_instruction.trim() || "ไม่มี",
  };
}

export function readAppointmentOcrTransfer(
  stored: string,
): AppointmentOcrTransfer | null {
  const value = JSON.parse(stored) as Partial<AppointmentOcrTransfer>;
  if (
    typeof value.appointment_date !== "string" ||
    typeof value.appointment_time !== "string" ||
    typeof value.preparation_instruction !== "string"
  ) {
    return null;
  }
  return value as AppointmentOcrTransfer;
}
