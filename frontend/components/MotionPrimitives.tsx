"use client";

import React, { useCallback, useEffect, useId, useLayoutEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { Search, X } from "lucide-react";

export function usePrefersReducedMotion(): boolean {
  const [reduced, setReduced] = useState(false);
  useEffect(() => {
    if (typeof window === "undefined" || !window.matchMedia) return;
    const mq = window.matchMedia("(prefers-reduced-motion: reduce)");
    setReduced(mq.matches);
    const onChange = (e: MediaQueryListEvent) => setReduced(e.matches);
    mq.addEventListener("change", onChange);
    return () => mq.removeEventListener("change", onChange);
  }, []);
  return reduced;
}

/* -------------------------------------------------------------------------- */
/* 1. Toggle Squash ("Accepting new projects")                                */
/* -------------------------------------------------------------------------- */
interface ToggleSquashProps {
  label: string;
  storageKey?: string;
  checked?: boolean;
  onChange?: (next: boolean) => void;
}

export function ToggleSquash({
  label,
  storageKey = "briefready_accepting_projects",
  checked: controlledChecked,
  onChange,
}: ToggleSquashProps) {
  const reduced = usePrefersReducedMotion();
  const [internalChecked, setInternalChecked] = useState<boolean>(() => {
    if (typeof window === "undefined") return true;
    try {
      const saved = window.localStorage.getItem(storageKey);
      return saved === null ? true : saved === "true";
    } catch {
      return true;
    }
  });
  const checked = controlledChecked ?? internalChecked;
  const [phase, setPhase] = useState<"idle" | "squash" | "rebound">("idle");
  const timer1 = useRef<number | null>(null);
  const timer2 = useRef<number | null>(null);

  const toggle = () => {
    const next = !checked;
    setInternalChecked(next);
    try {
      window.localStorage.setItem(storageKey, String(next));
    } catch {
      // ignore storage errors
    }
    onChange?.(next);

    if (reduced) return;
    if (timer1.current) window.clearTimeout(timer1.current);
    if (timer2.current) window.clearTimeout(timer2.current);
    setPhase("squash");
    timer1.current = window.setTimeout(() => {
      setPhase("rebound");
      timer2.current = window.setTimeout(() => setPhase("idle"), 120);
    }, 140);
  };

  useEffect(() => {
    return () => {
      if (timer1.current) window.clearTimeout(timer1.current);
      if (timer2.current) window.clearTimeout(timer2.current);
    };
  }, []);

  const knobTransform = (() => {
    const x = checked ? 24 : 0;
    if (reduced || phase === "idle") return `translateX(${x}px) scale(1, 1)`;
    if (phase === "squash") return `translateX(${x}px) scale(1.35, 0.8)`;
    return `translateX(${x}px) scale(0.95, 1.05)`;
  })();

  return (
    <div className="flex items-center justify-between gap-3 rounded-xl border border-[#E3DDD3] bg-[#FAF8F4] px-3.5 py-2.5">
      <span className="text-xs font-semibold text-[#1C1E26]">{label}</span>
      <button
        type="button"
        role="switch"
        aria-checked={checked}
        aria-label={label}
        onClick={toggle}
        onKeyDown={(e) => {
          if (e.key === " " || e.key === "Enter") {
            e.preventDefault();
            toggle();
          }
        }}
        className="relative h-8 w-14 shrink-0 rounded-full bg-[#D8D1C5] p-1 focus:outline-none focus-visible:ring-2 focus-visible:ring-[#C24926]"
      >
        <span
          aria-hidden="true"
          className="pointer-events-none absolute inset-0 rounded-full bg-[#C24926]"
          style={{
            opacity: checked ? 1 : 0,
            transition: reduced ? "opacity 150ms ease" : "opacity 220ms cubic-bezier(0.22, 1, 0.36, 1)",
          }}
        />
        <span
          aria-hidden="true"
          className="relative block h-6 w-6 rounded-full bg-white shadow-xs"
          style={{
            transform: knobTransform,
            transition: reduced
              ? "opacity 150ms ease"
              : phase === "rebound"
              ? "transform 120ms cubic-bezier(0.22, 1, 0.36, 1)"
              : "transform 260ms cubic-bezier(0.22, 1, 0.36, 1)",
          }}
        />
      </button>
    </div>
  );
}

/* -------------------------------------------------------------------------- */
/* 2. Magnetic Button                                                         */
/* -------------------------------------------------------------------------- */
interface MagneticButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  children: React.ReactNode;
}

export function MagneticButton({ children, className = "", onClick, ...rest }: MagneticButtonProps) {
  const reduced = usePrefersReducedMotion();
  const btnRef = useRef<HTMLButtonElement>(null);
  const [offset, setOffset] = useState({ x: 0, y: 0, lx: 0, ly: 0, pressed: false });
  const isTouch = useRef(false);

  useEffect(() => {
    isTouch.current = typeof window !== "undefined" && ("ontouchstart" in window || navigator.maxTouchPoints > 0);
  }, []);

  useEffect(() => {
    if (reduced) return;
    const onMove = (e: MouseEvent) => {
      if (isTouch.current || !btnRef.current) return;
      const rect = btnRef.current.getBoundingClientRect();
      const nearX = Math.max(rect.left - 60, Math.min(e.clientX, rect.right + 60));
      const nearY = Math.max(rect.top - 60, Math.min(e.clientY, rect.bottom + 60));
      const inZone =
        e.clientX >= rect.left - 60 &&
        e.clientX <= rect.right + 60 &&
        e.clientY >= rect.top - 60 &&
        e.clientY <= rect.bottom + 60 &&
        nearX === e.clientX &&
        nearY === e.clientY;
      if (!inZone) {
        setOffset((prev) => (prev.x === 0 && prev.y === 0 ? prev : { ...prev, x: 0, y: 0, lx: 0, ly: 0 }));
        return;
      }
      const cx = rect.left + rect.width / 2;
      const cy = rect.top + rect.height / 2;
      const dx = e.clientX - cx;
      const dy = e.clientY - cy;
      const clamp = (v: number, m: number) => Math.max(-m, Math.min(m, v));
      setOffset((prev) => ({
        ...prev,
        x: clamp(dx * 0.25, 10),
        y: clamp(dy * 0.25, 10),
        lx: clamp(dx * 0.12, 6),
        ly: clamp(dy * 0.12, 6),
      }));
    };
    window.addEventListener("mousemove", onMove, { passive: true });
    return () => window.removeEventListener("mousemove", onMove);
  }, [reduced]);

  return (
    <button
      ref={btnRef}
      onClick={onClick}
      onPointerDown={() => setOffset((p) => ({ ...p, pressed: true }))}
      onPointerUp={() => setOffset((p) => ({ ...p, pressed: false }))}
      onPointerLeave={() => setOffset({ x: 0, y: 0, lx: 0, ly: 0, pressed: false })}
      style={{
        transform: reduced
          ? undefined
          : `translate3d(${offset.x}px, ${offset.y}px, 0) scale(${offset.pressed ? 0.96 : 1})`,
        transition: reduced ? "opacity 150ms ease" : "transform 280ms cubic-bezier(0.22, 1, 0.36, 1)",
      }}
      className={className}
      {...rest}
    >
      <span
        className="inline-flex items-center gap-1.5"
        style={{
          transform: reduced ? undefined : `translate3d(${offset.lx}px, ${offset.ly}px, 0)`,
          transition: reduced ? undefined : "transform 280ms cubic-bezier(0.22, 1, 0.36, 1)",
        }}
      >
        {children}
      </span>
    </button>
  );
}

/* -------------------------------------------------------------------------- */
/* 3. Hold to Confirm ("Hold to agree")                                       */
/* -------------------------------------------------------------------------- */
interface HoldToAgreeButtonProps {
  onConfirm: () => Promise<void> | void;
  disabled?: boolean;
}

export function HoldToAgreeButton({ onConfirm, disabled }: HoldToAgreeButtonProps) {
  const reduced = usePrefersReducedMotion();
  const [progress, setProgress] = useState(0);
  const [holding, setHolding] = useState(false);
  const [agreed, setAgreed] = useState(false);
  const rafRef = useRef<number | null>(null);
  const startTimeRef = useRef<number>(0);
  const startProgRef = useRef<number>(0);
  const firedRef = useRef(false);

  const stopRaf = () => {
    if (rafRef.current !== null) {
      cancelAnimationFrame(rafRef.current);
      rafRef.current = null;
    }
  };

  const startHold = () => {
    if (disabled || agreed || firedRef.current) return;
    stopRaf();
    setHolding(true);
    startTimeRef.current = performance.now();
    startProgRef.current = progress;

    const tick = (now: number) => {
      const elapsed = now - startTimeRef.current;
      const next = Math.min(1, startProgRef.current + elapsed / 1500);
      setProgress(next);
      if (next >= 1) {
        firedRef.current = true;
        setHolding(false);
        setAgreed(true);
        void onConfirm();
        return;
      }
      rafRef.current = requestAnimationFrame(tick);
    };
    rafRef.current = requestAnimationFrame(tick);
  };

  const cancelHold = () => {
    if (!holding || firedRef.current) return;
    stopRaf();
    setHolding(false);
    const drainStart = performance.now();
    const drainFrom = progress;
    const drain = (now: number) => {
      const t = Math.min(1, (now - drainStart) / 300);
      const eased = 1 - Math.pow(1 - t, 3);
      setProgress(drainFrom * (1 - eased));
      if (t < 1) rafRef.current = requestAnimationFrame(drain);
    };
    rafRef.current = requestAnimationFrame(drain);
  };

  useEffect(() => stopRaf, []);

  return (
    <button
      type="button"
      disabled={disabled || agreed}
      aria-label="Press and hold to agree"
      onPointerDown={startHold}
      onPointerUp={cancelHold}
      onPointerLeave={cancelHold}
      onPointerCancel={cancelHold}
      onKeyDown={(e) => {
        if ((e.key === " " || e.key === "Enter") && !e.repeat) {
          e.preventDefault();
          startHold();
        }
      }}
      onKeyUp={(e) => {
        if (e.key === " " || e.key === "Enter") {
          e.preventDefault();
          cancelHold();
        }
      }}
      className="relative overflow-hidden rounded-lg bg-[#1C1E2F] px-3 py-1.5 text-xs font-semibold text-white select-none disabled:opacity-60"
    >
      <span
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 bg-[#C24926]"
        style={
          reduced
            ? { opacity: progress, transition: "opacity 150ms ease" }
            : { transform: `scaleX(${progress})`, transformOrigin: "left center" }
        }
      />
      <span className="relative z-10">{agreed ? "Agreed" : "Hold to agree"}</span>
    </button>
  );
}

/* -------------------------------------------------------------------------- */
/* 4. Tab Glide                                                               */
/* -------------------------------------------------------------------------- */
export interface GlideTabItem<T extends string> {
  key: T;
  label: string;
}

interface TabGlideBarProps<T extends string> {
  tabs: GlideTabItem<T>[];
  activeKey: T;
  onSelect: (key: T) => void;
  className?: string;
}

export function TabGlideBar<T extends string>({
  tabs,
  activeKey,
  onSelect,
  className = "",
}: TabGlideBarProps<T>) {
  const reduced = usePrefersReducedMotion();
  const containerRef = useRef<HTMLDivElement>(null);
  const btnRefs = useRef<Record<string, HTMLButtonElement | null>>({});
  const prevRect = useRef<{ left: number; width: number } | null>(null);
  const [indicator, setIndicator] = useState<{
    left: number;
    width: number;
    origin: string;
    duration: number;
  }>({ left: 0, width: 0, origin: "left", duration: 220 });

  const updateIndicator = useCallback(() => {
    const container = containerRef.current;
    const btn = btnRefs.current[activeKey];
    if (!container || !btn) return;
    const cRect = container.getBoundingClientRect();
    const bRect = btn.getBoundingClientRect();
    const left = bRect.left - cRect.left + container.scrollLeft;
    const width = bRect.width;
    const movingRight = prevRect.current ? left >= prevRect.current.left : true;
    prevRect.current = { left, width };
    setIndicator({
      left,
      width,
      origin: movingRight ? "left center" : "right center",
      duration: 280,
    });
  }, [activeKey]);

  useLayoutEffect(() => {
    updateIndicator();
  }, [updateIndicator, tabs.length]);

  useEffect(() => {
    window.addEventListener("resize", updateIndicator);
    return () => window.removeEventListener("resize", updateIndicator);
  }, [updateIndicator]);

  return (
    <div ref={containerRef} role="tablist" className={`relative flex ${className}`}>
      {tabs.map((tab) => {
        const active = tab.key === activeKey;
        return (
          <button
            key={tab.key}
            ref={(el) => {
              btnRefs.current[tab.key] = el;
            }}
            role="tab"
            aria-selected={active}
            type="button"
            onClick={() => onSelect(tab.key)}
            className={`relative shrink-0 px-3 py-2 text-xs font-medium whitespace-nowrap transition-colors ${
              active ? "text-[#1C1E26]" : "text-[#525666] hover:text-[#1C1E26]"
            }`}
          >
            {tab.label}
          </button>
        );
      })}
      <span
        aria-hidden="true"
        className="pointer-events-none absolute bottom-0 left-0 h-0.5 bg-[#C24926]"
        style={{
          width: `${Math.max(1, indicator.width)}px`,
          transform: `translateX(${indicator.left}px) scaleX(1)`,
          transformOrigin: indicator.origin,
          transition: reduced
            ? "opacity 150ms ease"
            : `transform ${indicator.duration}ms cubic-bezier(0.22, 1, 0.36, 1), width 320ms cubic-bezier(0.22, 1, 0.36, 1)`,
        }}
      />
    </div>
  );
}

/* -------------------------------------------------------------------------- */
/* 5. Button to Progress ("Create draft brief")                               */
/* -------------------------------------------------------------------------- */
interface ButtonToProgressProps {
  label: string;
  onComplete: () => Promise<void> | void;
  disabled?: boolean;
}

export function ButtonToProgress({ label, onComplete, disabled }: ButtonToProgressProps) {
  const reduced = usePrefersReducedMotion();
  const [state, setState] = useState<"idle" | "running" | "done" | "error">("idle");
  const [pct, setPct] = useState(0);
  const [errMsg, setErrMsg] = useState("");

  const run = async () => {
    if (disabled || state === "running") return;
    setState("running");
    setErrMsg("");
    setPct(15);

    const timer = window.setInterval(() => {
      setPct((p) => (p < 85 ? p + 10 : p));
    }, 180);

    try {
      await onComplete();
      window.clearInterval(timer);
      setPct(100);
      setState("done");
      window.setTimeout(() => {
        setState("idle");
        setPct(0);
      }, 600);
    } catch (err) {
      window.clearInterval(timer);
      setErrMsg(err instanceof Error ? err.message : "Failed. Try again.");
      setState("error");
      window.setTimeout(() => {
        setState("idle");
        setPct(0);
      }, 2200);
    }
  };

  return (
    <div className="inline-flex flex-col items-end gap-1">
      <button
        type="button"
        disabled={disabled || state === "running"}
        onClick={run}
        role={state === "running" ? "progressbar" : undefined}
        aria-valuenow={state === "running" ? pct : undefined}
        aria-valuemin={state === "running" ? 0 : undefined}
        aria-valuemax={state === "running" ? 100 : undefined}
        className={`relative flex items-center justify-center overflow-hidden rounded-lg text-xs font-semibold transition-all ${
          state === "running"
            ? "h-2 w-60 bg-[#E3DDD3]"
            : state === "error"
            ? "h-9 min-w-[148px] bg-rose-700 px-4 text-white"
            : "h-9 min-w-[148px] bg-[#C24926] px-4 text-white hover:bg-[#A93715]"
        } disabled:cursor-not-allowed`}
        style={{
          transitionDuration: reduced ? "150ms" : "300ms",
          transitionTimingFunction: "cubic-bezier(0.22, 1, 0.36, 1)",
        }}
      >
        {state === "running" ? (
          <span
            className="absolute inset-0 bg-[#C24926]"
            style={{
              transform: `scaleX(${pct / 100})`,
              transformOrigin: "left center",
              transition: reduced ? "none" : "transform 220ms cubic-bezier(0.22, 1, 0.36, 1)",
            }}
          />
        ) : state === "done" ? (
          <span>Done ✓</span>
        ) : state === "error" ? (
          <span>Error — Retry</span>
        ) : (
          <span>{label}</span>
        )}
      </button>
      {errMsg && (
        <span className="text-[11px] text-rose-700" role="alert">
          {errMsg}
        </span>
      )}
      <span className="sr-only" aria-live="polite">
        {state === "done" ? "Draft brief created" : state === "error" ? errMsg : ""}
      </span>
    </div>
  );
}

/* -------------------------------------------------------------------------- */
/* 6. Skeleton Handoff                                                        */
/* -------------------------------------------------------------------------- */
export function SkeletonHandoff({
  loading,
  children,
}: {
  loading: boolean;
  children: React.ReactNode;
}) {
  const reduced = usePrefersReducedMotion();
  const [revealed, setRevealed] = useState(!loading);

  useEffect(() => {
    if (!loading) {
      const id = window.setTimeout(() => setRevealed(true), 50);
      return () => window.clearTimeout(id);
    }
    setRevealed(false);
  }, [loading]);

  if (loading) {
    return (
      <div className="space-y-3" aria-busy="true" aria-label="Loading fit report">
        {[1, 2, 3].map((i) => (
          <div
            key={i}
            className="h-24 w-full animate-pulse rounded-xl border border-[#E3DDD3] bg-[#F5F1EA]"
          />
        ))}
        <div className="h-14 w-full animate-pulse rounded-xl border border-[#E3DDD3] bg-[#F5F1EA]" />
      </div>
    );
  }

  return (
    <div
      style={{
        clipPath: revealed ? "inset(0 0 0 0)" : "inset(0 100% 0 0)",
        opacity: revealed ? 1 : 0,
        transition: reduced
          ? "opacity 150ms ease"
          : "clip-path 500ms cubic-bezier(0.22, 1, 0.36, 1), opacity 250ms ease",
      }}
    >
      {children}
    </div>
  );
}

/* -------------------------------------------------------------------------- */
/* 7. Search Expand                                                           */
/* -------------------------------------------------------------------------- */
interface SearchExpandProps {
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
}

export function SearchExpand({
  value,
  onChange,
  placeholder = "Search projects or clients...",
}: SearchExpandProps) {
  const reduced = usePrefersReducedMotion();
  const [open, setOpen] = useState(false);
  const triggerRef = useRef<HTMLButtonElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const wrapRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (open) {
      const id = window.setTimeout(() => inputRef.current?.focus(), reduced ? 20 : 120);
      return () => window.clearTimeout(id);
    }
  }, [open, reduced]);

  useEffect(() => {
    const onDocClick = (e: MouseEvent) => {
      if (open && !value.trim() && wrapRef.current && !wrapRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    document.addEventListener("mousedown", onDocClick);
    return () => document.removeEventListener("mousedown", onDocClick);
  }, [open, value]);

  return (
    <div ref={wrapRef} className="relative h-12 w-full max-w-[320px]">
      <div
        className="relative flex h-12 items-center overflow-hidden rounded-full border border-[#E3DDD3] bg-white shadow-xs"
        style={{
          width: open ? "100%" : "48px",
          transition: reduced
            ? "opacity 150ms ease"
            : "width 350ms cubic-bezier(0.22, 1, 0.36, 1)",
        }}
      >
        <button
          ref={triggerRef}
          type="button"
          aria-label={open ? "Search input" : "Open search"}
          aria-expanded={open}
          onClick={() => setOpen(true)}
          className="flex h-12 w-12 shrink-0 items-center justify-center text-[#525666] hover:text-[#1C1E26]"
        >
          <Search className="h-4 w-4" />
        </button>

        {open && (
          <input
            ref={inputRef}
            type="text"
            value={value}
            onChange={(e) => onChange(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Escape") {
                onChange("");
                setOpen(false);
                triggerRef.current?.focus();
              }
            }}
            placeholder={placeholder}
            className="min-w-0 flex-1 bg-transparent pr-8 text-sm text-[#1C1E26] placeholder:text-[#525666]/60 focus:outline-none"
          />
        )}

        {open && value && (
          <button
            type="button"
            aria-label="Clear search"
            onClick={() => {
              onChange("");
              inputRef.current?.focus();
            }}
            className="absolute right-3 rounded-full p-1 text-[#525666] hover:bg-[#F5F1EA]"
          >
            <X className="h-3.5 w-3.5" />
          </button>
        )}
      </div>
    </div>
  );
}

/* -------------------------------------------------------------------------- */
/* 8. Origin-Aware Menu (rendered in document.body)                           */
/* -------------------------------------------------------------------------- */
export interface OriginMenuItem {
  label: string;
  disabled?: boolean;
  onSelect: () => void;
}

export function OriginMenu({
  items,
  label = "Project options",
}: {
  items: OriginMenuItem[];
  label?: string;
}) {
  const reduced = usePrefersReducedMotion();
  const [open, setOpen] = useState(false);
  const [pos, setPos] = useState({ top: 0, left: 0, origin: "top left" });
  const btnRef = useRef<HTMLButtonElement>(null);
  const menuRef = useRef<HTMLDivElement>(null);

  const openMenu = (e: React.MouseEvent) => {
    e.stopPropagation();
    if (open) {
      setOpen(false);
      return;
    }
    const rect = btnRef.current?.getBoundingClientRect();
    if (!rect) return;
    const menuW = 192;
    const menuH = items.length * 36 + 12;
    const flipLeft = rect.left + menuW > window.innerWidth - 12;
    const flipUp = rect.bottom + menuH > window.innerHeight - 12;
    const left = flipLeft ? Math.max(8, rect.right - menuW) : rect.left;
    const top = flipUp ? Math.max(8, rect.top - menuH - 6) : rect.bottom + 6;
    const origin = `${flipUp ? "bottom" : "top"} ${flipLeft ? "right" : "left"}`;
    setPos({ top, left, origin });
    setOpen(true);
  };

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setOpen(false);
        btnRef.current?.focus();
      }
    };
    const onClick = (e: MouseEvent) => {
      if (
        menuRef.current &&
        !menuRef.current.contains(e.target as Node) &&
        btnRef.current &&
        !btnRef.current.contains(e.target as Node)
      ) {
        setOpen(false);
      }
    };
    window.addEventListener("keydown", onKey);
    window.addEventListener("mousedown", onClick);
    return () => {
      window.removeEventListener("keydown", onKey);
      window.removeEventListener("mousedown", onClick);
    };
  }, [open]);

  return (
    <>
      <button
        ref={btnRef}
        type="button"
        aria-label={label}
        aria-haspopup="menu"
        aria-expanded={open}
        onClick={openMenu}
        className="flex h-8 w-8 items-center justify-center rounded-full border border-[#E3DDD3] bg-white text-xs font-bold text-[#525666] hover:bg-[#F5F1EA] hover:text-[#1C1E26]"
      >
        •••
      </button>
      {open &&
        typeof document !== "undefined" &&
        createPortal(
          <div
            ref={menuRef}
            role="menu"
            style={{
              position: "fixed",
              top: pos.top,
              left: pos.left,
              transformOrigin: pos.origin,
              transition: reduced ? "opacity 150ms ease" : "transform 180ms cubic-bezier(0.22, 1, 0.36, 1), opacity 180ms ease",
            }}
            className="z-50 w-48 rounded-xl border border-[#E3DDD3] bg-white p-1.5 shadow-lg"
          >
            {items.map((item) => (
              <button
                key={item.label}
                type="button"
                role="menuitem"
                disabled={item.disabled}
                onClick={(e) => {
                  e.stopPropagation();
                  if (item.disabled) return;
                  setOpen(false);
                  item.onSelect();
                }}
                className="flex w-full items-center rounded-lg px-2.5 py-1.5 text-left text-xs font-medium text-[#1C1E26] hover:bg-[#F5F1EA] disabled:cursor-not-allowed disabled:opacity-40"
              >
                {item.label}
              </button>
            ))}
          </div>,
          document.body
        )}
    </>
  );
}

/* -------------------------------------------------------------------------- */
/* 9. Velocity Tilt Slider ("Weekly hours" 0-80)                              */
/* -------------------------------------------------------------------------- */
interface VelocityTiltSliderProps {
  value: number;
  onChange: (val: number) => void;
}

export function VelocityTiltSlider({ value, onChange }: VelocityTiltSliderProps) {
  const reduced = usePrefersReducedMotion();
  const [tilt, setTilt] = useState(0);
  const lastMove = useRef<{ x: number; t: number }>({ x: 0, t: 0 });
  const resetTimer = useRef<number | null>(null);
  const isKeyboard = useRef(false);

  const handleRangeChange = (nextVal: number) => {
    onChange(Math.max(0, Math.min(80, nextVal)));
  };

  const handlePointerMove = (e: React.PointerEvent<HTMLInputElement>) => {
    if (reduced || isKeyboard.current) return;
    const now = performance.now();
    const dt = now - lastMove.current.t;
    if (dt > 0 && dt < 80) {
      const vx = (e.clientX - lastMove.current.x) / dt; // px/ms
      const nextTilt = Math.max(-20, Math.min(20, vx * 12));
      setTilt(nextTilt);
    }
    lastMove.current = { x: e.clientX, t: now };
    if (resetTimer.current) window.clearTimeout(resetTimer.current);
    resetTimer.current = window.setTimeout(() => setTilt(0), 60);
  };

  useEffect(() => {
    return () => {
      if (resetTimer.current) window.clearTimeout(resetTimer.current);
    };
  }, []);

  const pct = (Math.max(0, Math.min(80, value)) / 80) * 100;

  return (
    <div className="space-y-2 pt-4">
      <div className="relative">
        <div
          aria-hidden="true"
          style={{
            left: `calc(${pct}% - 16px)`,
            transform: `rotate(${reduced ? 0 : tilt}deg)`,
            transformOrigin: "bottom center",
            transition: reduced ? "opacity 150ms ease" : "transform 220ms cubic-bezier(0.22, 1, 0.36, 1)",
          }}
          className="pointer-events-none absolute -top-7 flex h-6 w-8 items-center justify-center rounded-md bg-[#1C1E2F] text-[11px] font-semibold text-white"
        >
          {value}
        </div>
        <input
          type="range"
          min={0}
          max={80}
          value={value}
          aria-label="Weekly available hours slider"
          onKeyDown={() => {
            isKeyboard.current = true;
            setTilt(0);
          }}
          onPointerDown={() => {
            isKeyboard.current = false;
          }}
          onPointerMove={handlePointerMove}
          onChange={(e) => handleRangeChange(Number(e.target.value))}
          className="w-full accent-[#C24926]"
        />
      </div>
    </div>
  );
}

/* -------------------------------------------------------------------------- */
/* 10. Liquid Heart ("Pin [project name]")                                    */
/* -------------------------------------------------------------------------- */
export function LiquidHeartButton({
  projectId,
  projectName,
}: {
  projectId: string;
  projectName: string;
}) {
  const reduced = usePrefersReducedMotion();
  const clipId = useId();
  const storageKey = `briefready_pin_${projectId}`;
  const [pinned, setPinned] = useState<boolean>(() => {
    if (typeof window === "undefined") return false;
    try {
      return window.localStorage.getItem(storageKey) === "true";
    } catch {
      return false;
    }
  });
  const [pressed, setPressed] = useState(false);
  const [pop, setPop] = useState(false);

  const toggle = (e: React.MouseEvent) => {
    e.stopPropagation();
    const next = !pinned;
    setPinned(next);
    try {
      window.localStorage.setItem(storageKey, String(next));
    } catch {
      // ignore
    }
    if (next && !reduced) {
      setPop(true);
      window.setTimeout(() => setPop(false), 260);
    }
  };

  return (
    <button
      type="button"
      aria-pressed={pinned}
      aria-label={`Pin ${projectName}`}
      onClick={toggle}
      onPointerDown={(e) => {
        e.stopPropagation();
        setPressed(true);
      }}
      onPointerUp={() => setPressed(false)}
      onPointerLeave={() => setPressed(false)}
      style={{
        transform: reduced ? undefined : `scale(${pressed ? 0.9 : pop ? 1.08 : 1})`,
        transition: reduced ? "opacity 150ms ease" : "transform 220ms cubic-bezier(0.22, 1, 0.36, 1)",
      }}
      className="flex h-8 w-8 items-center justify-center rounded-full border border-[#E3DDD3] bg-white hover:bg-[#F5F1EA]"
    >
      <svg viewBox="0 0 24 24" className="h-4 w-4">
        <defs>
          <clipPath id={clipId}>
            <path d="M12 21.35l-1.45-1.32C5.4 15.36 2 12.28 2 8.5 2 5.42 4.42 3 7.5 3c1.74 0 3.41.81 4.5 2.09C13.09 3.81 14.76 3 16.5 3 19.58 3 22 5.42 22 8.5c0 3.78-3.4 6.86-8.55 11.54L12 21.35z" />
          </clipPath>
        </defs>
        <g clipPath={`url(#${clipId})`}>
          <rect
            x="0"
            y="0"
            width="24"
            height="24"
            fill="#C24926"
            style={{
              transform: pinned ? "translateY(0px)" : "translateY(24px)",
              transition: reduced
                ? "opacity 150ms ease"
                : pinned
                ? "transform 900ms cubic-bezier(0.45, 0, 0.55, 1)"
                : "transform 400ms cubic-bezier(0.22, 1, 0.36, 1)",
            }}
          />
        </g>
        <path
          d="M12 21.35l-1.45-1.32C5.4 15.36 2 12.28 2 8.5 2 5.42 4.42 3 7.5 3c1.74 0 3.41.81 4.5 2.09C13.09 3.81 14.76 3 16.5 3 19.58 3 22 5.42 22 8.5c0 3.78-3.4 6.86-8.55 11.54L12 21.35z"
          fill="none"
          stroke={pinned ? "#C24926" : "#525666"}
          strokeWidth="1.75"
        />
      </svg>
    </button>
  );
}
