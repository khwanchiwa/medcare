"use client";

import { useEffect, useId, useMemo, useRef, useState } from "react";

type SearchableSelectProps = {
  label: string;
  options: readonly string[];
  value: string;
  onChange: (value: string) => void;
  placeholder: string;
  required?: boolean;
};

export function SearchableSelect({
  label,
  options,
  value,
  onChange,
  placeholder,
  required = false,
}: SearchableSelectProps) {
  const generatedId = useId();
  const listboxId = `${generatedId}-listbox`;
  const containerRef = useRef<HTMLDivElement>(null);
  const searchRef = useRef<HTMLInputElement>(null);
  const [isOpen, setIsOpen] = useState(false);
  const [query, setQuery] = useState("");

  const filteredOptions = useMemo(() => {
    const normalizedQuery = query.trim().toLocaleLowerCase("th");
    if (!normalizedQuery) return options;
    return options.filter((option) =>
      option.toLocaleLowerCase("th").includes(normalizedQuery),
    );
  }, [options, query]);

  useEffect(() => {
    if (isOpen) searchRef.current?.focus();
  }, [isOpen]);

  useEffect(() => {
    function handlePointerDown(event: PointerEvent) {
      if (!containerRef.current?.contains(event.target as Node)) {
        setIsOpen(false);
        setQuery("");
      }
    }
    document.addEventListener("pointerdown", handlePointerDown);
    return () => document.removeEventListener("pointerdown", handlePointerDown);
  }, []);

  function selectOption(option: string) {
    onChange(option);
    setIsOpen(false);
    setQuery("");
  }

  return (
    <div ref={containerRef} className="relative grid gap-2 text-base font-semibold text-slate-800">
      <label id={`${generatedId}-label`}>
        {label}
        {required ? <span className="ml-1 text-red-500" aria-hidden="true">*</span> : null}
      </label>
      <button
        type="button"
        role="combobox"
        aria-labelledby={`${generatedId}-label`}
        aria-controls={listboxId}
        aria-expanded={isOpen}
        aria-haspopup="listbox"
        aria-required={required}
        onClick={() => setIsOpen((current) => !current)}
        onKeyDown={(event) => {
          if (event.key === "Escape") {
            setIsOpen(false);
            setQuery("");
          }
        }}
        className="flex min-h-11 w-full items-center rounded-card border border-slate-200 bg-slate-50/70 px-4 py-2.5 text-left text-base shadow-inner shadow-slate-100 transition-[background-color,border-color,box-shadow] focus:border-blue-400 focus:bg-white focus:outline-none focus:ring-2 focus:ring-blue-100"
      >
        <span className={value ? "text-slate-800" : "text-slate-400"}>
          {value || placeholder}
        </span>
        <span className={`ml-auto text-slate-500 transition-transform ${isOpen ? "-rotate-90" : "rotate-90"}`} aria-hidden="true">
          ›
        </span>
      </button>
      {isOpen ? (
        <div className="absolute left-0 right-0 top-full z-30 mt-2 overflow-hidden rounded-card border border-slate-200 bg-white shadow-xl">
          <div className="border-b border-slate-100 p-2">
            <input
              ref={searchRef}
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === "Escape") {
                  setIsOpen(false);
                  setQuery("");
                }
                if (event.key === "Enter" && filteredOptions.length === 1) {
                  event.preventDefault();
                  selectOption(filteredOptions[0]);
                }
              }}
              placeholder="ค้นหาตัวเลือก..."
              aria-label={`ค้นหา${label}`}
              className="min-h-10 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 text-base font-normal text-slate-800 outline-none placeholder:text-slate-400 focus:border-blue-400 focus:bg-white focus:ring-2 focus:ring-blue-100"
            />
          </div>
          <div id={listboxId} role="listbox" aria-labelledby={`${generatedId}-label`} className="max-h-56 overflow-y-auto p-1.5">
            {filteredOptions.length ? filteredOptions.map((option) => (
              <button
                key={option}
                type="button"
                role="option"
                aria-selected={option === value}
                onClick={() => selectOption(option)}
                className={`flex min-h-10 w-full items-center rounded-xl px-3 py-2 text-left text-sm transition ${
                  option === value
                    ? "bg-blue-50 font-bold text-blue-700"
                    : "font-medium text-slate-700 hover:bg-slate-50"
                }`}
              >
                {option}
              </button>
            )) : (
              <p className="px-3 py-4 text-center text-sm font-normal text-slate-500">
                ไม่พบตัวเลือก
              </p>
            )}
          </div>
        </div>
      ) : null}
    </div>
  );
}
