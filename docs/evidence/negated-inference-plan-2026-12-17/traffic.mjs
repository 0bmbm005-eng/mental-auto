// Only for this experiment. Keep the complete original audit, including GETs.
export function checkResult(reason, entry, expected) {
  if (!reason) return null;
  const initial = expected === undefined;
  if (reason !== (initial ? 'Ollama API traffic observed within the last 5 minutes'
    : 'Unexpected or unconfirmed Ollama API traffic')) return reason;
  const events = initial ? entry.recent : entry.events;
  const active = events.filter(e => !(e.method === 'GET' && (
    (e.path === '/api/codex/v1/models?client_version=0.178.0' && e.status === 200) ||
    (e.path === '/api/codex/v1/responses' && e.status === 426))));
  return active.length === (expected ?? 0) && active.every(e =>
    e.method === 'POST' && e.path === '/api/chat' && e.status === 200) ? null : reason;
}
