"use client";

import { type FormEvent, type ReactNode, useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";

import { saveMedication, type MedicationRecord } from "@/features/health/api";
import {
  AMOUNT_PER_TIME_OPTIONS,
  combineFrequencyDetails,
  FREQUENCY_OPTIONS,
  mapAmountPerTime,
  mapFrequency,
  mapMealInstruction,
  MEAL_INSTRUCTION_OPTIONS,
  OTHER_OPTION,
  resolveSelectChoice,
  splitFrequencyDetails,
  type SelectChoice,
} from "@/features/medication/select-options";
import {
  MEDICATION_OCR_STORAGE_KEY,
  readMedicationOcrTransfer,
} from "@/features/ocr/medication-transfer";
import { ApiError } from "@/lib/api-client";
import { Button } from "../ui/button";
import { Card } from "../ui/card";
import { Input } from "../ui/input";
import { SearchableSelect } from "../ui/searchable-select";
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

const MAX_REMINDER_TIMES = 4;

function normalizeScannedReminderTimes(values: string[] | undefined): string[] {
  if (!values?.length) return [""];
  const normalized = values.flatMap((value) => {
    const match = value.match(/(\d{1,2})[:.](\d{2})/);
    if (!match) return [];
    const hours = Number(match[1]);
    const minutes = Number(match[2]);
    if (hours > 23 || minutes > 59) return [];
    return [`${String(hours).padStart(2, "0")}:${String(minutes).padStart(2, "0")}`];
  });
  return normalized.length ? [...new Set(normalized)].slice(0, MAX_REMINDER_TIMES) : [""];
}

function formatThaiDate(value: string): string {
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

function ThaiDateField({
  id,
  label,
  value,
  onChange,
}: {
  id: string;
  label: string;
  value: string;
  onChange: (value: string) => void;
}) {
  const inputRef = useRef<HTMLInputElement>(null);

  function openPicker() {
    const input = inputRef.current;
    if (!input) return;
    if (typeof input.showPicker === "function") input.showPicker();
    else input.click();
  }

  return (
    <div className="grid gap-2 text-base font-semibold text-slate-800">
      <label htmlFor={id}>{label}</label>
      <div className="relative flex min-h-11 items-center rounded-card border border-slate-200 bg-slate-50/70 pl-4 shadow-inner shadow-slate-100 transition-[background-color,border-color,box-shadow] focus-within:border-blue-400 focus-within:bg-white focus-within:ring-2 focus-within:ring-blue-100">
        <span className={value ? "text-slate-800" : "text-slate-400"}>
          {formatThaiDate(value)}
        </span>
        <input
          ref={inputRef}
          id={id}
          type="date"
          lang="th-TH"
          value={value}
          onChange={(event) => onChange(event.target.value)}
          className="absolute bottom-0 right-0 h-px w-px opacity-0"
          aria-label={`${label} วัน เดือน พุทธศักราช`}
        />
        <button
          type="button"
          onClick={openPicker}
          className="ml-auto grid h-11 w-12 shrink-0 place-items-center rounded-r-card text-slate-900 transition hover:bg-blue-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500"
          aria-label={`เปิดปฏิทิน${label}`}
        >
          <TablerIcon name="calendar-time" className="h-5 w-5" />
        </button>
      </div>
    </div>
  );
}

export function MedicationForm({
  mode,
  medication,
  patientId,
  returnTo = "/patient/dashboard",
  onSaved,
}: {
  mode: "edit" | "view";
  medication?: MedicationRecord;
  patientId?: string;
  returnTo?: string;
  onSaved?: () => void;
}) {
  const router = useRouter();
  const initialFrequency = splitFrequencyDetails(medication?.frequency ?? "");
  const [name, setName] = useState(medication?.name ?? "");
  const [dosage, setDosage] = useState(medication?.dosage ?? "");
  const [quantityChoice, setQuantityChoice] = useState<SelectChoice>(() =>
    mapAmountPerTime(medication?.quantity ?? ""),
  );
  const [frequencyChoice, setFrequencyChoice] = useState<SelectChoice>(() =>
    mapFrequency(initialFrequency.frequency),
  );
  const [mealInstructionChoice, setMealInstructionChoice] = useState<SelectChoice>(() =>
    mapMealInstruction(initialFrequency.mealInstruction),
  );
  const [times, setTimes] = useState<string[]>(medication?.reminder_times.length ? medication.reminder_times : [""]);
  const [instructions, setInstructions] = useState(medication?.instructions ?? "");
  const [startDate, setStartDate] = useState(medication?.start_date ?? "");
  const [endDate, setEndDate] = useState(medication?.end_date ?? "");
  const [error, setError] = useState("");
  const [isSaving, setIsSaving] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    const quantity = resolveSelectChoice(quantityChoice);
    const frequencyValue = resolveSelectChoice(frequencyChoice);
    const mealInstruction = resolveSelectChoice(mealInstructionChoice);
    const frequency = combineFrequencyDetails(frequencyValue, mealInstruction);
    if (!quantity || !frequencyValue) {
      setError("กรุณาระบุจำนวนที่ทานต่อครั้งและความถี่ในการรับประทาน");
      return;
    }
    setIsSaving(true);
    try {
      await saveMedication(
        {
          name: name.trim(),
          dosage: dosage.trim(),
          quantity,
          frequency,
          reminder_times: times.map((value) => value.trim()).filter(Boolean),
          instructions: instructions.trim() || null,
          start_date: startDate || null,
          end_date: endDate || null,
        },
        medication?.id,
        patientId,
      );
      onSaved?.();
      router.push(returnTo);
      router.refresh();
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "ไม่สามารถบันทึกรายการยาได้ กรุณาลองใหม่");
    } finally {
      setIsSaving(false);
    }
  }

  useEffect(() => {
    if (medication) return;
    const timer = window.setTimeout(() => {
      const stored = sessionStorage.getItem(MEDICATION_OCR_STORAGE_KEY);
      if (!stored) return;
      try {
        const scanned = readMedicationOcrTransfer(stored);
        if (!scanned) return;
        setName(scanned.name);
        setDosage(scanned.dosage);
        setQuantityChoice(mapAmountPerTime(scanned.quantity));
        const frequencyDetails = splitFrequencyDetails(scanned.frequency);
        setFrequencyChoice(mapFrequency(frequencyDetails.frequency));
        setMealInstructionChoice(mapMealInstruction(frequencyDetails.mealInstruction));
        setTimes(normalizeScannedReminderTimes(scanned.times));
        setStartDate(scanned.startDate);
        setEndDate(scanned.endDate);
        setInstructions(scanned.instructions);
      } catch {
        // Ignore invalid temporary OCR data and leave the form empty.
      } finally {
        sessionStorage.removeItem(MEDICATION_OCR_STORAGE_KEY);
      }
    }, 0);
    return () => window.clearTimeout(timer);
  }, [medication]);

  return (
    <Card className="mx-auto w-full max-w-5xl rounded-[28px] border-slate-200 bg-slate-50/60 p-4 shadow-[0_10px_30px_rgba(20,46,86,0.06)] sm:p-6">
      <form className="grid gap-6" onSubmit={handleSubmit}>
        <FormSection title="ข้อมูลยา" description="ระบุชื่อและขนาดยาตามฉลากหรือใบสั่งยา">
          <div className="grid gap-5 md:grid-cols-2">
            <Input label="ชื่อยา" value={name} onChange={(event) => setName(event.target.value)} placeholder="เช่น Metformin" className={inputStyle} required />
            <Input label="ขนาดยา" value={dosage} onChange={(event) => setDosage(event.target.value)} placeholder="เช่น 500 mg" className={inputStyle} required />
          </div>
        </FormSection>

        <FormSection title="การรับประทาน" description="กำหนดจำนวน ความถี่ และความสัมพันธ์กับมื้ออาหาร">
          <div className="grid gap-5 md:grid-cols-2">
            <div className="grid content-start gap-2">
          <SearchableSelect
            label="จำนวนที่ทานต่อครั้ง"
            options={AMOUNT_PER_TIME_OPTIONS}
            value={quantityChoice.selected}
            onChange={(selected) => setQuantityChoice((current) => ({
              selected,
              custom: selected === OTHER_OPTION ? current.custom : "",
            }))}
            placeholder="เลือกจำนวนต่อครั้ง"
            required
          />
          {quantityChoice.selected === OTHER_OPTION ? (
            <Input
              label="ระบุจำนวนต่อครั้ง"
              value={quantityChoice.custom}
              onChange={(event) => setQuantityChoice({
                selected: OTHER_OPTION,
                custom: event.target.value,
              })}
              placeholder="เช่น 1 เม็ดครึ่ง"
              className={inputStyle}
              required
            />
          ) : null}
            </div>
            <div className="grid content-start gap-2">
          <SearchableSelect
            label="ความถี่ในการรับประทาน"
            options={FREQUENCY_OPTIONS}
            value={frequencyChoice.selected}
            onChange={(selected) => setFrequencyChoice((current) => ({
              selected,
              custom: selected === OTHER_OPTION ? current.custom : "",
            }))}
            placeholder="เลือกความถี่"
            required
          />
          {frequencyChoice.selected === OTHER_OPTION ? (
            <Input
              label="ระบุความถี่"
              value={frequencyChoice.custom}
              onChange={(event) => setFrequencyChoice({
                selected: OTHER_OPTION,
                custom: event.target.value,
              })}
              placeholder="เช่น ทุก 5 ชั่วโมง"
              className={inputStyle}
              required
            />
          ) : null}
            </div>
            <div className="grid content-start gap-2 md:col-span-2">
          <SearchableSelect
            label="ก่อนหรือหลังอาหาร"
            options={MEAL_INSTRUCTION_OPTIONS}
            value={mealInstructionChoice.selected}
            onChange={(selected) => setMealInstructionChoice((current) => ({
              selected,
              custom: selected === OTHER_OPTION ? current.custom : "",
            }))}
            placeholder="เลือกความสัมพันธ์กับมื้ออาหาร"
          />
          {mealInstructionChoice.selected === OTHER_OPTION ? (
            <Input
              label="ระบุวิธีรับประทานกับมื้ออาหาร"
              value={mealInstructionChoice.custom}
              onChange={(event) => setMealInstructionChoice({
                selected: OTHER_OPTION,
                custom: event.target.value,
              })}
              placeholder="เช่น ก่อนอาหาร 2 ชั่วโมง"
              className={inputStyle}
              required
            />
          ) : null}
            </div>
          </div>
        </FormSection>

        <FormSection title="การแจ้งเตือน" description="เลือกช่วงเวลาที่ต้องการรับการแจ้งเตือนการใช้ยา">
          <div className="grid gap-3">
          <div className="flex items-center justify-between gap-3">
            <label className="font-semibold text-navy-900">
              เวลาแจ้งเตือน
              <span className="ml-1 text-red-500" aria-hidden="true">*</span>
            </label>
            <button
              type="button"
              onClick={() => setTimes((current) => current.length < MAX_REMINDER_TIMES ? [...current, ""] : current)}
              disabled={times.length >= MAX_REMINDER_TIMES}
              className="inline-flex min-h-8 items-center gap-1 rounded-lg bg-blue-50 px-3 text-sm font-semibold text-blue-600 transition hover:bg-blue-100"
            >
              <TablerIcon name="plus" className="h-4 w-4" /> เพิ่มเวลา
            </button>
          </div>
          <div className="grid gap-2">
            {times.map((time, index) => (
              <div className="flex items-center gap-2" key={index}>
                <div className="relative w-full">
                  <input
                    aria-label={`เวลาแจ้งเตือนครั้งที่ ${index + 1}`}
                    type="time"
                    lang="th-TH"
                    step="60"
                    value={time}
                    onChange={(event) => setTimes((current) => current.map((value, itemIndex) => itemIndex === index ? event.target.value : value))}
                    className="min-h-11 w-full rounded-card border border-slate-200 bg-slate-50/70 px-4 py-2.5 pr-14 text-base text-navy-900 shadow-inner shadow-slate-100 transition-[background-color,border-color,box-shadow] focus:border-blue-400 focus:bg-white focus:outline-none focus:ring-2 focus:ring-blue-100"
                    required
                  />
                  <span className="pointer-events-none absolute inset-y-0 right-10 flex items-center text-sm font-semibold text-slate-500">น.</span>
                </div>
                {times.length > 1 ? (
                  <button
                    type="button"
                    aria-label={`ลบเวลาแจ้งเตือนครั้งที่ ${index + 1}`}
                    onClick={() => setTimes((current) => current.filter((_, itemIndex) => itemIndex !== index))}
                    className="grid h-11 w-11 shrink-0 place-items-center rounded-xl border border-red-100 bg-red-50 text-red-600 transition hover:bg-red-100"
                  >
                    <TablerIcon name="x" className="h-5 w-5" />
                  </button>
                ) : null}
              </div>
            ))}
          </div>
          </div>
        </FormSection>

        <FormSection title="ระยะเวลาการใช้ยา" description="ระบุวันเริ่มต้นและวันสิ้นสุด หากมี">
          <div className="grid gap-5 md:grid-cols-2">
            <ThaiDateField id="medication-start-date" label="วันเริ่มต้น" value={startDate} onChange={setStartDate} />
            <ThaiDateField id="medication-end-date" label="วันสิ้นสุด" value={endDate} onChange={setEndDate} />
          </div>
        </FormSection>

        <FormSection title="คำแนะนำจากฉลาก" description="ตรวจสอบข้อความจากฉลากยา และแก้ไขได้หากจำเป็น">
          <Input label="คำแนะนำ" value={instructions} onChange={(event) => setInstructions(event.target.value)} placeholder="เช่น ทานหลังอาหาร" className={inputStyle} />
        </FormSection>

        {error ? <p className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-semibold text-red-600" role="alert">{error}</p> : null}
        <div className="flex justify-end border-t border-slate-200 pt-6 [&_button]:min-h-12 [&_button]:w-full [&_button]:px-6 [&_button]:text-base sm:[&_button]:w-auto">
          <Button disabled={isSaving} icon={<TablerIcon name="check" />} type="submit">{isSaving ? "กำลังบันทึก..." : mode === "edit" ? "บันทึกการแก้ไขยา" : "เพิ่มยาใหม่"}</Button>
        </div>
      </form>
    </Card>
  );
}
