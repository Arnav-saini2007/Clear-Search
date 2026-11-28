import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Clear Search | Open-Source Intelligence & AI Entity Resolution",
  description: "An open-source OSINT platform combining multi-source web crawling with local AI entity resolution.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="dark">
      <body className="bg-black text-white antialiased selection:bg-cyan-500 selection:text-black">
        {children}
      </body>
    </html>
  );
}