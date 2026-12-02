import React, { useEffect, useState } from 'react';
import ForgeReconciler, { Box, Heading, Inline, Link, Lozenge, SectionMessage, Spinner, Stack, Strong, Text } from '@forge/react';
import { invoke } from '@forge/bridge';

const day = (d) => { const t = Date.parse(d); return Number.isNaN(t) ? '' : new Date(t).toISOString().slice(0, 10); };

function Statement({ s }) {
  const where = s.source === 'page' ? s.page : s.source;
  return (
    <Box>
      <Text>{s.text}</Text>
      <Inline space="space.100">
        <Lozenge appearance={s.kind === 'reversal' ? 'moved' : 'success'}>{s.kind === 'reversal' ? 'changed' : 'decided'}</Lozenge>
        <Text>
          {[s.author, day(s.date), where].filter(Boolean).join(' · ')}
        </Text>
        {s.url ? <Link href={s.url} openNewTab>open</Link> : null}
      </Inline>
    </Box>
  );
}

function App() {
  const [card, setCard] = useState(null);
  useEffect(() => {
    invoke('getContext').then(setCard).catch((e) => setCard({ error: String(e) }));
  }, []);

  if (!card) return <Spinner label="Reading the history of this issue" />;
  if (card.error) return <SectionMessage appearance="error"><Text>{card.error}</Text></SectionMessage>;

  return (
    <Stack space="space.200">
      {card.warnings.map((w, i) => (
        <SectionMessage key={i} appearance={w.type === 'no-why' ? 'information' : 'warning'}>
          <Text>{w.message}</Text>
        </SectionMessage>
      ))}
      <Box>
        <Heading size="small">Why this exists</Heading>
        <Text>{card.why || 'Nobody wrote it down yet.'}</Text>
        <Text>
          Raised by <Strong>{card.origin.reporter || 'unknown'}</Strong> on {day(card.origin.created)}
          {card.origin.parent ? ` under ${card.origin.parent.key} ${card.origin.parent.summary || ''}` : ''}
        </Text>
      </Box>
      {card.decisions.length + card.reversals.length > 0 ? (
        <Stack space="space.100">
          <Heading size="small">Decision trail</Heading>
          {[...card.decisions, ...card.reversals]
            .sort((a, b) => String(a.date).localeCompare(String(b.date)))
            .map((s, i) => <Statement key={i} s={s} />)}
        </Stack>
      ) : null}
      {card.related.length ? (
        <Stack space="space.050">
          <Heading size="small">Connected work</Heading>
          {card.related.map((r) => (
            <Text key={r.key}>{`${r.relation} ${r.key} ${r.summary} (${r.status})`}</Text>
          ))}
        </Stack>
      ) : null}
      {card.people.length ? (
        <Text>
          Ask: {card.people.slice(0, 3).map((p) => p.name).join(', ')}
        </Text>
      ) : null}
    </Stack>
  );
}

ForgeReconciler.render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
