import type { Metadata } from "next";
import { Inter, JetBrains_Mono } from "next/font/google";
import "./globals.css";
import Providers from "@/components/Providers";
import { Toaster } from "sonner";

const inter = Inter({
  subsets: ["latin"],
  display: "swap",
  variable: "--font-inter",
});

const jetbrainsMono = JetBrains_Mono({
  subsets: ["latin"],
  display: "swap",
  variable: "--font-mono",
});

export const metadata: Metadata = {
  title: "Quorum — Collective Intelligence Platform",
  description: "Make every group decision measurably better. AI-powered anonymous surveys, live meeting intelligence, and decision outcome tracking.",
  keywords: ["collective intelligence", "meeting AI", "decision intelligence", "groupthink", "anonymous surveys"],
  icons: { icon: "/favicon.ico" },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className={`dark ${inter.variable} ${jetbrainsMono.variable}`}>
      <body className="min-h-screen bg-surface-dim antialiased font-sans">
        <Providers>
          {children}
        </Providers>
        <Toaster theme="dark" position="top-right" richColors />
      </body>
    </html>
  );
}


