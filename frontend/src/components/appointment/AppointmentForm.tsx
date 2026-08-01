"use client";

import { type FormEvent, type ReactNode, useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";

import { saveAppointment, type AppointmentRecord } from "@/features/health/api";
import {
  APPOINTMENT_OCR_STORAGE_KEY,
  readAppointmentOcrTransfer,
} from "@/features/ocr/appointment-transfer";
import { ApiError } from "@/lib/api-client";
import { Button } from "../ui/button";
import { Card } from "../ui/card";
import { Input } from "../ui/input";
import { TablerIcon } from "../ui/tabler-icons";

const inputStyle = "!min-h-10 !py-2.5 border-slate-200 bg-slate-50/70 shadow-inner shadow-slate-100 transition-[background-color,border-color,box-shadow] focus:border-blue-400 focus:bg-white focus:outline-none focus:ring-2 focus:ring-blue-100";

function FormSection({
  title,
  description,
  children,
}: {
  title: string;
  description?: string;
  children: ReactNode;
}) {
  return (
    <section className="rounded-[20px] border border-slate-200 bg-white p-5 shadow-[0_6px_20px_rgba(20,46,86,0.05)] sm:p-6">
      <div className="border-b border-slate-100 pb-4">
        <h2 className="text-xl font-bold text-slate-950 sm:text-2xl">{title}</h2>
        {description ? <p className="mt-1 text-sm leading-6 text-slate-500 sm:text-base">{description}</p> : null}
      </div>
      <div className="mt-5">{children}</div>
    </section>
  );
}

function formatThaiAppointmentDate(value: string): string {
  const [year, month, day] = value.split("-").map(Number);
  if (!year || !month || !day) return "วัน/เดือน/พ.ศ.";
  const date = new Date(year, month - 1, day);
  if (
    date.getFullYear() !== year ||
    date.getMonth() !== month - 1 ||
    date.getDate() !== day
  ) {
    return "วัน/เดือน/พ.ศ.";
  }
  return new Intl.DateTimeFormat("th-TH-u-ca-buddhist", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
  }).format(date);
}

export function AppointmentForm({
  appointment,
  patientId,
  returnTo = "/patient/dashboard",
  onSaved,
}: {
  appointment?: AppointmentRecord;
  patientId?: string;
  returnTo?: string;
  onSaved?: () => void;
}) {
  const router = useRouter();
  const [title, setTitle] = useState(appointment?.title ?? "");
  const [date, setDate] = useState(appointment?.appointment_date ?? "");
  const [time, setTime] = useState(appointment?.appointment_time.slice(0, 5) ?? "");
  const [notes, setNotes] = useState(appointment?.notes ?? "");
  const [error, setError] = useState("");
  const [isSaving, setIsSaving] = useState(false);
  const dateInputRef = useRef<HTMLInputElement>(null);

  function openDatePicker() {
    const input = dateInputRef.current;
    if (!input) return;
    if (typeof input.showPicker === "function") input.showPicker();
    else input.click();
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setIsSaving(true);
    try {
      await saveAppointment(
        {
          title: title.trim(),
          hospital: appointment?.hospital ?? null,
          appointment_date: date,
          appointment_time: time,
          notes: notes.trim() || null,
        },
        appointment?.id,
        patientId,
      );
      onSaved?.();
      router.push(returnTo);
      router.refresh();
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "ไม่สามารถบันทึกนัดหมายได้ กรุณาลองใหม่");
    } finally {
      setIsSaving(false);
    }
  }

  useEffect(() => {
    if (appointment) return;
    const timer = window.setTimeout(() => {
      const stored = sessionStorage.getItem(APPOINTMENT_OCR_STORAGE_KEY);
      if (!stored) return;
      try {
        const scanned = readAppointmentOcrTransfer(stored);
        if (!scanned) return;
        setDate(scanned.appointment_date);
        setTime(scanned.appointment_time);
        setNotes(scanned.preparation_instruction);
        if (process.env.NODE_ENV !== "production") {
          console.debug("[appointment-ocr] form-state", {
            appointment_date: scanned.appointment_date,
            appointment_time: scanned.appointment_time,
            preparation_instruction: scanned.preparation_instruction,
          });
        }
      } catch {
        // Ignore invalid temporary OCR data and leave the form empty.
      } finally {
        sessionStorage.removeItem(APPOINTMENT_OCR_STORAGE_KEY);
      }
    }, 0);
    return () => window.clearTimeout(timer);
  }, [appointment]);

  return (
    <Card className="mx-auto w-full max-w-4xl rounded-[28px] border-slate-200 bg-slate-50/60 p-4 shadow-[0_10px_30px_rgba(20,46,86,0.06)] sm:p-6">
      <form className="grid gap-6" onSubmit={handleSubmit}>
        <FormSection title="รายละเอียดนัดหมาย" description="ระบุชื่อนัดหมาย วันที่ และเวลาที่ต้องไปพบแพทย์">
          <div className="grid gap-5 md:grid-cols-2">
            <div className="md:col-span-2">
              <Input label="ชื่อนัดหมาย" value={title} onChange={(event) => setTitle(event.target.value)} placeholder="เช่น ตรวจติดตามความดัน" className={inputStyle} required />
            </div>
            <div className="grid gap-2 text-base font-semibold text-slate-800">
          <label htmlFor="appointment-date">
            วันที่นัด
            <span className="ml-1 text-red-500" aria-hidden="true">*</span>
          </label>
          <div className="relative flex min-h-11 items-center rounded-card border border-slate-200 bg-slate-50/70 pl-4 shadow-inner shadow-slate-100 transition-[background-color,border-color,box-shadow] focus-within:border-blue-400 focus-within:bg-white focus-within:ring-2 focus-within:ring-blue-100">
            <span className={date ? "text-slate-800" : "text-slate-400"}>
              {formatThaiAppointmentDate(date)}
            </span>
            <input
              ref={dateInputRef}
              id="appointment-date"
              type="date"
              lang="th-TH"
              value={date}
              onChange={(event) => setDate(event.target.value)}
              className="absolute bottom-0 right-0 h-px w-px opacity-0"
              aria-label="วันที่นัด วัน เดือน พุทธศักราช"
              required
            />
            <button
              type="button"
              onClick={openDatePicker}
              className="ml-auto grid h-11 w-12 shrink-0 place-items-center rounded-r-card text-slate-900 transition hover:bg-blue-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500"
              aria-label="เปิดปฏิทินวันที่นัด"
            >
              <TablerIcon name="calendar-time" className="h-5 w-5" />
            </button>
          </div>
            </div>
            <Input label="เวลาที่นัด" type="time" lang="th-TH" step="60" value={time} onChange={(event) => setTime(event.target.value)} className={inputStyle} required />
          </div>
        </FormSection>

        <FormSection title="ข้อปฏิบัติก่อนพบแพทย์" description="ตรวจสอบข้อความจากใบนัด และแก้ไขได้หากจำเป็น">
          <Input label="ข้อปฏิบัติ" value={notes} onChange={(event) => setNotes(event.target.value)} placeholder="เช่น งดอาหารและน้ำหลังเที่ยงคืน" className={inputStyle} />
        </FormSection>

        {error ? <p className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-semibold text-red-600" role="alert">{error}</p> : null}
        <div className="flex justify-end border-t border-slate-200 pt-6 [&_button]:min-h-12 [&_button]:w-full [&_button]:px-6 [&_button]:text-base sm:[&_button]:w-auto">
          <Button disabled={isSaving} icon={<TablerIcon name="check" />} type="submit">{isSaving ? "กำลังบันทึก..." : appointment ? "บันทึกการแก้ไขนัดหมาย" : "สร้างนัดหมายใหม่"}</Button>
        </div>
      </form>
    </Card>
  );
}
