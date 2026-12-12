// Logo AIPM : un « A » dont la barre est une coche (réponse vérifiée).
// Le A prend la couleur du texte, la coche la couleur d'accent du thème.
export default function Logo({ size = 28, className = "" }) {
  return (
    <svg className={"logo " + className} width={size} height={size} viewBox="0 0 120 120" fill="none"
      strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M28 100 60 20 92 100" stroke="currentColor" strokeWidth="16" />
      <path d="M41 72 54 84 80 56" stroke="var(--acc)" strokeWidth="13" />
    </svg>
  );
}
