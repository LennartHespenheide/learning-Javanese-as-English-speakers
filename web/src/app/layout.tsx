import type { Metadata, Viewport } from "next";
import { Bricolage_Grotesque, Inter } from "next/font/google";
import "./globals.css";
import { ReviewProvider } from "@/lib/reviews";
import { Nav } from "@/components/Nav";

// next/font downloads these at build time and serves them from this site: browsers never contact Google.
const inter = Inter({ variable: "--font-inter", subsets: ["latin", "latin-ext"] });
const display = Bricolage_Grotesque({ variable: "--font-display-face", subsets: ["latin", "latin-ext"] });

export const metadata: Metadata = {
  title: { default: "keminter", template: "%s · keminter" },
  description: "Sinau basa Jawa, gratis. Learn polite Javanese for free.",
};

export const viewport: Viewport = {
  themeColor: "#0a1d3c",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${inter.variable} ${display.variable} h-full antialiased`}>
      <body className="min-h-full flex flex-col">
        <ReviewProvider>
          <Nav />
          <main className="mx-auto w-full max-w-3xl flex-1 px-4 pb-28 pt-6 sm:pb-12">{children}</main>
        </ReviewProvider>
      </body>
    </html>
  );
}
