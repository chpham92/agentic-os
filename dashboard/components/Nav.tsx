"use client";

import { usePathname } from "next/navigation";
import Link from "next/link";
import { logout } from "@/app/actions";

const TABS = [
  { href: "/", label: "processes" },
  { href: "/approvals", label: "approvals" },
  { href: "/runs", label: "runs" },
  { href: "/costs", label: "costs" },
  { href: "/kpis", label: "kpis" },
  { href: "/notifications", label: "notify" },
];

export default function Nav({ pending }: { pending: number }) {
  const path = usePathname();
  const isActive = (href: string) =>
    href === "/" ? path === "/" : path.startsWith(href);

  return (
    <nav className="nav">
      <span className="brand">
        <span className="pulse" />
        aios
      </span>
      {TABS.map((t) => (
        <Link
          key={t.href}
          href={t.href}
          className={`tab${isActive(t.href) ? " active" : ""}`}
        >
          {t.label}
          {t.href === "/approvals" && pending > 0 && (
            <span className="count">{pending}</span>
          )}
        </Link>
      ))}
      <span className="spacer" />
      <form action={logout}>
        <button className="tab" type="submit" style={{ border: "none", cursor: "pointer", background: "none" }}>
          sign out
        </button>
      </form>
    </nav>
  );
}
