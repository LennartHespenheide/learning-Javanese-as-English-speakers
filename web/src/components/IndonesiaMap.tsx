import type { Introduction } from "@/lib/course";

type MapData = NonNullable<Introduction["map"]>;

/** Indonesia's provinces with labels laid over the map. On phones only Java's provinces are labelled. */
export function IndonesiaMap({ map }: { map: MapData }) {
  return (
    <figure className="-mx-4 sm:mx-0">
      <div className="relative w-full" style={{ aspectRatio: "786 / 361" }}>
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src={map.src} alt={map.alt} className="absolute inset-0 h-full w-full" />
        {map.labels.map((l) => (
          <span key={l.text} aria-hidden="true"
            style={{ left: `${l.x}%`, top: `${l.y}%` }}
            className={`pointer-events-none absolute whitespace-nowrap leading-none
              ${l.java ? "font-display text-[9px] font-extrabold text-[#c2410c] sm:text-[10px]" : "hidden text-[9px] text-[#4b5f80] md:block"}`}>
            {l.arrow === "up" && <span className="block">↑</span>}
            {l.text}
            {l.arrow === "down" && <span className="block">↓</span>}
          </span>
        ))}
      </div>
      <figcaption className="mt-2 px-4 text-xs text-muted sm:px-0">
        The six provinces of Java are marked.{" "}
        <a href={map.creditUrl} className="underline decoration-line underline-offset-2 hover:text-fg" target="_blank" rel="noopener noreferrer">{map.credit}</a>
      </figcaption>
    </figure>
  );
}
