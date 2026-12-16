/** Gerçek ilanları sentetik örneklerden ayıran rozet. Sentetik ilanlarda bir şey göstermez. */
export default function KaynakRozeti({ kaynak, className = "" }) {
  if (kaynak !== "gercek") return null;
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-md border border-marka/30 bg-marka-acik px-1.5 py-0.5 text-xs font-semibold text-marka ${className}`}
      title="Çanakkale'den elle derlenen gerçek bir ilan"
    >
      <span aria-hidden="true">●</span> Gerçek ilan
    </span>
  );
}
