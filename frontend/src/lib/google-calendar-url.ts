export type GoogleCalendarAppointment = {
  title: string;
  hospital?: string | null;
  appointment_date: string;
  appointment_time: string;
  notes?: string | null;
};

const GOOGLE_CALENDAR_EVENT_URL = "https://calendar.google.com/calendar/render";

function compactDateTime(date: string, time: string) {
  const normalizedTime = time.slice(0, 8).padEnd(8, ":00");
  return `${date.replaceAll("-", "")}T${normalizedTime.replaceAll(":", "")}`;
}

export function buildGoogleCalendarUrl(appointment: GoogleCalendarAppointment) {
  const start = new Date(
    `${appointment.appointment_date}T${appointment.appointment_time.slice(0, 8)}+07:00`,
  );
  const end = new Date(start.getTime() + 60 * 60 * 1000);
  const endDate = new Intl.DateTimeFormat("sv-SE", {
    timeZone: "Asia/Bangkok",
  }).format(end);
  const endTime = new Intl.DateTimeFormat("en-GB", {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hour12: false,
    timeZone: "Asia/Bangkok",
  }).format(end);
  const notes = appointment.notes?.trim();

  const params = new URLSearchParams({
    action: "TEMPLATE",
    text: appointment.title.trim(),
    dates: `${compactDateTime(appointment.appointment_date, appointment.appointment_time)}/${compactDateTime(endDate, endTime)}`,
    ctz: "Asia/Bangkok",
    details: notes
      ? `ข้อปฏิบัติก่อนพบแพทย์: ${notes}`
      : "สร้างจากระบบ MedCare",
    location: appointment.hospital?.trim() ?? "",
  });

  return `${GOOGLE_CALENDAR_EVENT_URL}?${params.toString()}`;
}
