"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { Input } from "@/components/ui/input";
import { resetPassword } from "@/features/auth/api";
import { ApiError } from "@/lib/api-client";

export default function ResetPasswordPage() {
  const [tokens, setTokens] = useState<{ access_token: string; refresh_token: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const [success, setSuccess] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      const params = new URLSearchParams(window.location.hash.slice(1));
      const accessToken = params.get("access_token");
      const refreshToken = params.get("refresh_token");
      if (accessToken && refreshToken) {
        setTokens({ access_token: accessToken, refresh_token: refreshToken });
      } else {
        setError(params.get("error_description") || "ลิงก์ตั้งรหัสผ่านไม่ถูกต้องหรือหมดอายุ");
      }
    }, 0);
    return () => window.clearTimeout(timer);
  }, []);

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!tokens) return;
    const formData = new FormData(event.currentTarget);
    const password = String(formData.get("password") ?? "");
    const confirmation = String(formData.get("confirmation") ?? "");
    if (password !== confirmation) {
      setError("รหัสผ่านทั้งสองช่องไม่ตรงกัน");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await resetPassword({ ...tokens, password });
      setSuccess(true);
      window.history.replaceState(null, "", "/reset-password");
    } catch (caughtError) {
      setError(caughtError instanceof ApiError ? caughtError.message : "ไม่สามารถตั้งรหัสผ่านใหม่ได้");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="flex min-h-[calc(100vh-64px)] items-center justify-center bg-slate-50 px-4 py-8">
      <div className="w-full max-w-[460px] rounded-[24px] border border-slate-200 bg-white p-6 shadow-xl shadow-blue-900/10 md:p-7">
        <h1 className="text-center text-3xl font-bold text-slate-950">ตั้งรหัสผ่านใหม่</h1>
        {success ? (
          <div className="mt-6 grid gap-4 text-center">
            <p role="status" className="rounded-xl border border-green-200 bg-green-50 px-4 py-3 text-green-700">ตั้งรหัสผ่านใหม่สำเร็จแล้ว</p>
            <Link href="/login" className="font-semibold text-[#0F4C81]">กลับไปเข้าสู่ระบบ</Link>
          </div>
        ) : (
          <form className="mt-6 grid gap-4" onSubmit={handleSubmit}>
            <Input name="password" label="รหัสผ่านใหม่" type="password" minLength={8} autoComplete="new-password" required hint="อย่างน้อย 8 ตัวอักษร" />
            <Input name="confirmation" label="ยืนยันรหัสผ่านใหม่" type="password" minLength={8} autoComplete="new-password" required />
            {error ? <p role="alert" className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">{error}</p> : null}
            <button type="submit" disabled={busy || !tokens} className="min-h-12 rounded-2xl bg-gradient-to-r from-[#0F4C81] to-[#2A7CC7] px-5 font-semibold text-white disabled:opacity-50">
              {busy ? "กำลังบันทึก..." : "บันทึกรหัสผ่านใหม่"}
            </button>
            <Link href="/login" className="text-center text-sm font-semibold text-[#0F4C81]">กลับไปหน้าเข้าสู่ระบบ</Link>
          </form>
        )}
      </div>
    </section>
  );
}
