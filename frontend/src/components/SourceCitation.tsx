import { Citation } from "../lib/api";

type Props = {
  citations: Citation[];
};

export function SourceCitation({ citations }: Props) {
  if (!citations.length) return null;
  return (
    <div className="citations">
      <span className="citations-label">Sources</span>
      <ul>
        {citations.map((cite) => (
          <li key={`${cite.source}-${cite.page}`}>
            {cite.source}
            {cite.page ? ` (p. ${cite.page})` : ""}
          </li>
        ))}
      </ul>
    </div>
  );
}
