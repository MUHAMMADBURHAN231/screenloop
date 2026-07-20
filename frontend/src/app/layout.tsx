import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "ScreenLoop — Explainable Resume Screener",
  description: "Auditable AI hiring decisions with multi-agent reasoning traces",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
