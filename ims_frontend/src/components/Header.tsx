"use client";

import Image from "next/image";
import { useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { useLanguage } from "@/contexts/LanguageContext";

type AuthUser = {
  id: number;
  name?: string | null;
  email?: string;
  username?: string;
  role?: string | null;
};

interface HeaderProps {
  variant?: "login" | "dashboard";
}

function IconButton(props: React.ButtonHTMLAttributes<HTMLButtonElement>) {
  const { children, className = "", ...rest } = props;
  return (
    <button
      type="button"
      className={[
        "h-9 w-9 inline-grid place-items-center rounded-md border border-black/[.08]",
        "bg-white hover:bg-black/[.03] transition-colors",
        className,
      ].join(" ")}
      {...rest}
    >
      {children}
    </button>
  );
}

export default function Header({ variant = "dashboard" }: HeaderProps) {
  const router = useRouter();
  const { language, setLanguage } = useLanguage();
  const [user, setUser] = useState<AuthUser | null>(null);
  const [mounted, setMounted] = useState(false);
  const [showLangDropdown, setShowLangDropdown] = useState(false);

  useEffect(() => {
    try {
      const raw = localStorage.getItem("authUser");
      if (raw) setUser(JSON.parse(raw));
    } finally {
      setMounted(true);
    }
  }, []);

  const initials = useMemo(() => {
    if (!mounted) return "";
    const display = user?.name || user?.username || user?.email || "";
    const parts = display.trim().split(/\s+/);
    if (!parts.length) return "U";
    const first = parts[0]?.[0] || "";
    const last = parts.length > 1 ? parts[parts.length - 1]?.[0] || "" : "";
    return (first + last).toUpperCase() || "U";
  }, [mounted, user]);

  const displayName = mounted ? (user?.name || user?.username || "Guest") : "";
  const displayRole = mounted ? (user?.role || "—") : "";

  const handleLogout = () => {
    try {
      localStorage.removeItem("authUser");
    } catch {}
    router.push("/"); // redirect to base URL
  };

  return (
    <header className="sticky top-0 z-20 bg-white/80 backdrop-blur supports-[backdrop-filter]:bg-white/65 border-b border-black/[.08]">
      <div className="mx-auto max-w-[1600px] h-16 px-3 md:px-4 flex items-center justify-between relative">
        {/* Left: Logos */}
        <div className="flex items-center gap-3">
          <div className="h-10 w-10 rounded-full bg-white ring-1 ring-black/[.08] grid place-items-center overflow-hidden">
            <Image src="/Logo.png" alt="L&T" width={26} height={26} />
          </div>
          <div className="h-10 w-10 rounded-full bg-white ring-1 ring-black/[.08] grid place-items-center overflow-hidden">
            <Image src="/mp-logo.png" alt="MP Logo" width={26} height={26} />
          </div>
        </div>

        {/* Center: Title */}
        <div className="absolute left-1/2 -translate-x-1/2 text-center hidden md:block">
          <div className="text-[15px] font-semibold tracking-wide">
            ISP Kalisindh Phase I Project, MP
          </div>
          <div className="text-[11px] text-black/60">
            Narmada Valley Development Authority, Government of Madhya Pradesh
          </div>
        </div>

        {/* Right: Controls */}
        <div className="flex items-center gap-2 md:gap-3">
          {variant === "dashboard" && (
            <>
              <IconButton aria-label="Home">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none">
                  <path d="M4 11l8-7 8 7" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/>
                  <path d="M5 10.5V20h5v-5h4v5h5v-9.5" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/>
                </svg>
              </IconButton>
              <IconButton aria-label="Notifications">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none">
                  <path d="M15 17H9m9-1V11a6 6 0 10-12 0v5l-2 2h16l-2-2z" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/>
                </svg>
              </IconButton>
            </>
          )}

          {/* Language Dropdown */}
          <div className="relative">
            <button
              type="button"
              onClick={() => setShowLangDropdown(!showLangDropdown)}
              className="h-9 px-3 rounded-md border border-black/[.12] bg-white text-sm hover:bg-black/[.03] flex items-center gap-2"
            >
              {language === 'en' ? 'English' : 'हिंदी'}
              <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
              </svg>
            </button>
            
            {showLangDropdown && (
              <>
                {/* Backdrop */}
                <div 
                  className="fixed inset-0 z-10" 
                  onClick={() => setShowLangDropdown(false)}
                />
                
                {/* Dropdown Menu */}
                <div className="absolute right-0 mt-2 w-40 bg-white rounded-md shadow-lg border border-black/[.08] py-1 z-20">
                  <button
                    onClick={() => {
                      setLanguage('en');
                      setShowLangDropdown(false);
                    }}
                    className={`w-full px-4 py-2 text-left text-sm hover:bg-gray-50 transition-colors ${
                      language === 'en' ? 'bg-blue-50 text-blue-600 font-medium' : 'text-gray-700'
                    }`}
                  >
                    English
                  </button>
                  <button
                    onClick={() => {
                      setLanguage('hi');
                      setShowLangDropdown(false);
                    }}
                    className={`w-full px-4 py-2 text-left text-sm hover:bg-gray-50 transition-colors ${
                      language === 'hi' ? 'bg-blue-50 text-blue-600 font-medium' : 'text-gray-700'
                    }`}
                  >
                    हिंदी (Hindi)
                  </button>
                </div>
              </>
            )}
          </div>

          {variant === "dashboard" && (
            <>
              <div className="flex items-center gap-2 pl-1">
                <div
                  className="h-9 w-9 rounded-full bg-[#e8f0ff] text-[#1f3ad6] text-sm grid place-items-center"
                  suppressHydrationWarning
                >
                  {mounted ? initials : ""}
                </div>
                <div className="leading-tight hidden sm:block" suppressHydrationWarning>
                  <div className="text-sm font-medium">{displayName}</div>
                  <div className="text-[11px] text-black/60">{displayRole}</div>
                </div>
              </div>

              <button
                type="button"
                onClick={handleLogout}
                className="ml-1 h-9 px-3 rounded-md border border-black/[.12] bg-white text-sm hover:bg-black/[.03] text-red-600"
                aria-label="Logout"
                title="Logout"
              >
                Logout
              </button>
            </>
          )}
        </div>
      </div>
    </header>
  );
}