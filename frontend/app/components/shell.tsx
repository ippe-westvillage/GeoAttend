"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const NAV = [
  { href: "/", label: "Dashboard" },
  { href: "/courses", label: "Courses" },
  { href: "/classrooms", label: "Classrooms" },
  { href: "/calendar", label: "Calendar" },
  { href: "/attendance", label: "Attendance" },
  { href: "/maps", label: "Maps" },
  { href: "/settings", label: "Settings" },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <span>ClassAttendTrack</span>
          <span>Operations Console</span>
        </div>
        <nav className="nav">
          {NAV.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className={`nav-link ${pathname === item.href ? "active" : ""}`.trim()}
            >
              {item.label}
            </Link>
          ))}
        </nav>
      </aside>
      <main className="main-area">{children}</main>
    </div>
  );
}
