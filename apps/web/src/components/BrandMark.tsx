/**
 * The Falay "flowing F" mark. Rendered as a CSS mask over `currentColor`, so one asset
 * serves light (black) and dark (reversed white) themes without recolouring the artwork.
 * Source: raster concept from the brand reference v1 (vector master pending).
 */
export function BrandMark({ size = 28 }: { size?: number }) {
  return (
    <span
      className="brand-mark"
      aria-hidden="true"
      style={{ width: Math.round(size * 1.4), height: size }}
    />
  );
}
