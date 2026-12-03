import type { Metadata } from "next";
import "./style.css";

export const metadata: Metadata = {
  title: "VEYORA | Predictive Supply Chain Intelligence",
  description: "Forecast demand and understand inventory exposure.",
};

export default function Layout({ children }: { children: React.ReactNode }) {
  return <html lang="en"><body><a className="skip" href="#main">Skip to content</a>{children}</body></html>;
}
