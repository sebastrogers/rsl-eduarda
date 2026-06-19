import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "RSL — IA em Saúde Materna",
  description: "Mapa interativo da revisão sistemática sobre IA aplicada à saúde materna",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="pt-BR">
      <body>{children}</body>
    </html>
  );
}
