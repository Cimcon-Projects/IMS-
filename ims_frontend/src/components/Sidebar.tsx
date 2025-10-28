"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";

type Item = {
  href: string;
  label: string;
  icon: React.ReactNode;
};

const icon = {
  grid: (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none">
      <rect x="3" y="3" width="8" height="8" rx="2" stroke="currentColor" strokeWidth="1.5"/>
      <rect x="13" y="3" width="8" height="8" rx="2" stroke="currentColor" strokeWidth="1.5"/>
      <rect x="3" y="13" width="8" height="8" rx="2" stroke="currentColor" strokeWidth="1.5"/>
      <rect x="13" y="13" width="8" height="8" rx="2" stroke="currentColor" strokeWidth="1.5"/>
    </svg>
  ),
  layout: (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none">
      <rect x="3" y="3" width="18" height="18" rx="3" stroke="currentColor" strokeWidth="1.5"/>
      <path d="M3 9.5h18M9 21V9.5" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round"/>
    </svg>
  ),
  chart: (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none">
      <path d="M4 19h16" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round"/>
      <path d="M7 15v-4M12 15V7M17 15v-6" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round"/>
    </svg>
  ),
  alert: (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none">
      <path d="M12 3l9 16H3l9-16z" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round"/>
      <path d="M12 9v4M12 17h.01" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round"/>
    </svg>
  ),
  user: (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none">
      <circle cx="12" cy="8" r="4" stroke="currentColor" strokeWidth="1.5"/>
      <path d="M4 20a8 8 0 0116 0" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round"/>
    </svg>
  ),
  gear: (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none">
      <path d="M12 8a4 4 0 100 8 4 4 0 000-8z" stroke="currentColor" strokeWidth="1.5"/>
      <path d="M19 12a7.02 7.02 0 00-.11-1.25l2.02-1.56-2-3.46-2.4.9A7.05 7.05 0 0014.5 4h-5A7.05 7.05 0 008.5 6.63l-2.4-.9-2 3.46 2.02 1.56A7.02 7.02 0 006 12c0 .43.04.84.11 1.25l-2.02 1.56 2 3.46 2.4-.9A7.05 7.05 0 009.5 20h5c.53 0 1.04-.06 1.53-.19l2.4.9 2-3.46-2.02-1.56c.07-.41.11-.82.11-1.25z" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round"/>
    </svg>
  ),
  chevronLeft: (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none">
      <path d="M15 18l-6-6 6-6" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/>
    </svg>
  ),
  chevronRight: (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none">
      <path d="M9 6l6 6-6 6" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/>
    </svg>
  ),
};

const items: Item[] = [
  { href: "/oms-dashboard", label: "OMS Dashboard", icon: icon.grid },
  { href: "/ams-dashboard", label: "AMS Dashboard", icon: icon.layout },
  { href: "/reports-analytics", label: "Reports & Analytics", icon: icon.chart },
  { href: "/grievances", label: "Grievances", icon: icon.alert },
  { href: "/user-management", label: "User Management", icon: icon.user },
  { href: "/configuration", label: "Configuration", icon: icon.gear },
];

export default function Sidebar() {
  const pathname = usePathname();
  const [collapsed, setCollapsed] = useState(false);

  return (
    <aside
      className={[
        "h-[calc(100vh-4rem)] shrink-0 border-r border-black/[.08] bg-white text-[#111] sticky top-16",
        "hidden md:flex md:flex-col",
        collapsed ? "w-16" : "w-[260px]",
      ].join(" ")}
    >
      <div className="px-2 pt-3 pb-1">
        <button
          type="button"
          onClick={() => setCollapsed((v) => !v)}
          className="h-8 w-8 inline-grid place-items-center rounded-md border border-black/[.08] bg-white hover:bg-black/[.03] text-black/80"
          aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          title={collapsed ? "Expand" : "Collapse"}
        >
          {collapsed ? icon.chevronRight : icon.chevronLeft}
        </button>
      </div>

      <nav className="flex-1 overflow-y-auto py-2">
        <ul className="space-y-1 px-2">
          {items.map((it) => {
            const active = pathname === it.href;
            return (
              <li key={it.href}>
                <Link
                  href={it.href}
                  className={[
                    "flex items-center h-10 rounded-md transition-colors",
                    collapsed ? "justify-center px-0" : "gap-2 px-3",
                    active ? "bg-[#EEF2FF] text-[#1f3ad6] font-medium" : "hover:bg-black/[.04]",
                  ].join(" ")}
                  aria-label={it.label}
                  title={collapsed ? it.label : undefined}
                >
                  <span aria-hidden className="shrink-0">{it.icon}</span>
                  {!collapsed && <span className="truncate">{it.label}</span>}
                </Link>
              </li>
            );
          })}
        </ul>
      </nav>
    </aside>
  );
}