import type { Identity } from "./api";

export function IdentityBar({ identity }: { identity: Identity | null }) {
  const text = identity?.text || "Your research identity will take shape as you file papers into the library.";
  return (
    <div className="identity" data-testid="identity-line" title={text}>
      {text}
    </div>
  );
}
