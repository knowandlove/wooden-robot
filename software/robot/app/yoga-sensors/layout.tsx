import type { Metadata } from "next";
import type { ReactNode } from "react";

export const metadata: Metadata = { title: "Yoga Sensor Lab — Wooden Robot" };

export default function YogaLabLayout({ children }: { children: ReactNode }) {
  return children;
}
