import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "RetainIQ | Customer Success Intelligence",
  description: "A synthetic customer retention and lifecycle intelligence portfolio demo.",
};

export default function RootLayout({children}: Readonly<{children: React.ReactNode}>) {
  return <html lang="en"><body>{children}</body></html>;
}
