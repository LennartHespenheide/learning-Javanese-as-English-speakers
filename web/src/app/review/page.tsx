import type { Metadata } from "next";
import { ReviewSession } from "@/components/ReviewSession";

export const metadata: Metadata = { title: "Review" };

export default function ReviewPage() {
  return (
    <div>
      <h1 className="mb-6 font-display text-3xl font-semibold">Daily review</h1>
      <ReviewSession />
    </div>
  );
}
