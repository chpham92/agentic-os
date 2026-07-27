import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "aios · process table",
  description: "Agentic OS control surface — loops, approvals, cost, KPIs.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
