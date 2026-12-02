import type { Picture } from "@/lib/course";

/** An image with caption. Placeholders (low-resolution stand-ins from the 2007 course) are marked as such. */
export function Figure({ pic, className = "", tile = false }: { pic: Picture; className?: string; tile?: boolean }) {
  return (
    <figure className={className}>
      {/* Plain img: the stand-ins are tiny files from the 2007 course, so next/image adds nothing yet. */}
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img src={pic.src} alt={pic.alt} loading="lazy"
        className={`w-full max-w-md rounded-xl object-cover ${tile ? "aspect-[4/3]" : ""}`} />
      {(pic.caption || pic.placeholder || pic.credit) && (
        <figcaption className="mt-1.5 max-w-md text-xs text-muted">
          {pic.caption}
          {pic.placeholder && <span className="ml-1 rounded bg-surface-2 px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider">Placeholder</span>}
          {pic.credit && <span className="block opacity-80">{pic.credit}</span>}
        </figcaption>
      )}
    </figure>
  );
}
