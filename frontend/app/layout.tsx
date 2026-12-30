import type { Metadata } from "next";
import "./globals.css";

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
    <html lang="en">
      <body className="antialiased">{children}</body>
    </html>
  );
}
