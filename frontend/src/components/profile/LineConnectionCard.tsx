"use client";

import { useEffect, useState } from "react";

import {
  disconnectLine,
  getLineStatus,
  startLineConnection,
  type LineConnectionStatus,
} from "@/features/line/api";
import { ApiError } from "@/lib/api-client";
import { Button } from "../ui/button";
import { Card } from "../ui/card";
import { TablerIcon } from "../ui/tabler-icons";

export function LineConnectionCard() {
  const [status, setStatus] = useState<LineConnectionStatus | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isWorking, setIsWorking] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const callbackMessage = params.get("line_connected") === "1"
      ? "เชื่อมบัญชี LINE สำเร็จแล้ว"
      : "";
    const callbackError = params.get("line_error") ?? "";
    if (callbackMessage || callbackError) {
      window.history.replaceState({}, "", window.location.pathname);
      queueMicrotask(() => {
        setMessage(callbackMessage);
        setError(callbackError);
      });
    }
    getLineStatus()
      .then(setStatus)
      .catch((caught) =>
        setError(caught instanceof ApiError ? caught.message : "โหลดสถานะ LINE ไม่สำเร็จ"),
      )
      .finally(() => setIsLoading(false));
  }, []);

  async function connect() {
    setIsWorking(true);
    setError("");
    try {
      const result = await startLineConnection();
      window.location.assign(result.authorization_url);
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "เริ่มเชื่อมต่อ LINE ไม่สำเร็จ");
      setIsWorking(false);
    }
  }

  async function disconnect() {
    setIsWorking(true);
    setError("");
    try {
      const result = await disconnectLine();
      setStatus((current) => current ? { ...current, connected: false } : current);
      setMessage(result.message);
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "ยกเลิกการเชื่อมต่อไม่สำเร็จ");
    } finally {
      setIsWorking(false);
    }
  }

  return (
    <Card className="grid gap-4 rounded-[24px] border-[#06C755]/25 bg-white p-5 sm:p-6">
      <div className="flex items-start gap-4">
        <span className="grid h-12 w-12 shrink-0 place-items-center rounded-2xl bg-[#06C755]/10 text-[#06C755]">
          <TablerIcon name="link" className="h-6 w-6" />
        </span>
        <div>
          <h2 className="text-xl font-bold text-navy-900">การแจ้งเตือนผ่าน LINE</h2>
          <p className="mt-1 text-slate-600">
            เชื่อมเพียงครั้งเดียวเพื่อรับแจ้งเตือนยาและนัดหมายจาก MedCare
          </p>
        </div>
      </div>

      {isLoading ? <p className="font-semibold text-slate-500">กำลังตรวจสอบสถานะ...</p> : null}
      {!isLoading && status?.connected ? (
        <div className="rounded-2xl bg-emerald-50 px-4 py-3 text-emerald-800">
          <p className="font-bold">เชื่อมบัญชี LINE แล้ว</p>
          {status.display_name ? <p className="mt-1 text-sm">บัญชี: {status.display_name}</p> : null}
          <p className="mt-1 text-sm">กรุณาเพิ่ม LINE Official Account ของ MedCare เป็นเพื่อนเพื่อรับข้อความ</p>
        </div>
      ) : null}
      {!isLoading && status && !status.configured ? (
        <p className="rounded-2xl bg-amber-50 px-4 py-3 font-semibold text-amber-800">
          ผู้ดูแลระบบยังไม่ได้ตั้งค่า LINE
        </p>
      ) : null}
      {message ? <p className="rounded-2xl bg-emerald-50 px-4 py-3 font-semibold text-emerald-700">{message}</p> : null}
      {error ? <p className="rounded-2xl bg-red-50 px-4 py-3 font-semibold text-red-700" role="alert">{error}</p> : null}

      {!isLoading && status?.connected ? (
        <Button disabled={isWorking} icon={<TablerIcon name="x" />} onClick={disconnect} variant="danger">
          {isWorking ? "กำลังยกเลิก..." : "ยกเลิกการเชื่อมต่อ"}
        </Button>
      ) : (
        <Button disabled={isLoading || isWorking || !status?.configured} icon={<TablerIcon name="link" />} onClick={connect} variant="success">
          {isWorking ? "กำลังเชื่อมต่อ..." : "เชื่อมบัญชี LINE"}
        </Button>
      )}
    </Card>
  );
}
