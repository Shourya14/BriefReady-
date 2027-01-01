import type { Metadata } from "next";
import { Instrument_Serif, Plus_Jakarta_Sans } from "next/font/google";
import "./globals.css";

const instrumentSerif = Instrument_Serif({
  weight: "400",
  subsets: ["latin"],
  variable: "--font-display",
});

const plusJakartaSans = Plus_Jakarta_Sans({
  weight: ["400", "500", "600"],
  subsets: ["latin"],
  variable: "--font-body",
});

export const metadata: Metadata = {
  title: "BriefReady — Turn vague client requests into checked briefs",
  description:
    "BriefReady helps freelancers and small teams turn messy client requests into verified briefs, questions, fit reports, and change records.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className={`${instrumentSerif.variable} ${plusJakartaSans.variable}`}>
      <body className="bg-surface text-on-surface font-body antialiased selection:bg-accent-peach selection:text-on-surface">
        {children}
      </body>
    </html>
  );
}
