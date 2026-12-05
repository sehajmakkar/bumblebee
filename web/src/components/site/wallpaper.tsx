/*
  The backdrop the glass bends. Liquid Glass paints from the DOM (background
  colours, linear and radial gradients, text, inline SVG; not masks, filters
  or ::before), so this is plain gradients on real elements.

  Graphite only, no hue: a faint neutral light from the top and the 64 px
  grid. The grid lines are what you see bend at a glass rim.
*/
export function Wallpaper({ className = "" }: { className?: string }) {
  return (
    <div
      aria-hidden
      className={`pointer-events-none absolute inset-0 ${className}`}
      style={{
        background: [
          "radial-gradient(60% 50% at 50% 0%, rgba(255, 255, 255, 0.07) 0%, rgba(255, 255, 255, 0) 70%)",
          "linear-gradient(180deg, #0f1012 0%, #0a0b0d 70%)",
        ].join(", "),
      }}
    >
      <div className="grid-bg absolute inset-0 [mask-image:linear-gradient(180deg,black_40%,transparent)]" />
    </div>
  );
}
