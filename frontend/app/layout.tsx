import type { Metadata } from "next";
import "./globals.css";
import SessionGate from "@/components/SessionGate";

export const metadata: Metadata = {
  title: "AURA — Smart Wardrobe",
  description: "Your AI-powered personal stylist and wardrobe curator",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body
        // Grammarly adds data-new-gr-c-s-check-loaded/data-gr-ext-installed
        // before React starts. Ignore root attribute noise only; hydration
        // diagnostics inside the application remain enabled.
        suppressHydrationWarning
        style={{
          background: "var(--aura-cream)",
          minHeight: "100vh",
          margin: "0px",
        }}
      >
        <SessionGate>{children}</SessionGate>
      </body>
    </html>
  );
}
