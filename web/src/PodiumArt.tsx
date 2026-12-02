import { useEffect, useState } from 'react';
import { api } from './api';
import { podiumImage, type ArchivedPodium } from './podiumExport';

export function PodiumArt({ refresh }: { refresh: string }) {
  const [archives, setArchives] = useState<ArchivedPodium[]>([]);
  const [selected, setSelected] = useState('');
  const [error, setError] = useState('');
  const [preview, setPreview] = useState('');
  const [busy, setBusy] = useState(false);
  const [retry, setRetry] = useState(0);
  useEffect(() => {
    let active = true; setError('');
    api.podiumArchives().then(result => { if (active) { setArchives(result.temporadas); setSelected(result.temporadas[0]?.temporada || ''); } })
      .catch(() => { if (active) setError('Não foi possível consultar as artes. O fechamento mensal não é afetado.'); });
    return () => { active = false; };
  }, [refresh, retry]);
  const month = archives.find(item => item.temporada === selected);
  useEffect(() => {
    let active = true; let url = ''; setPreview('');
    if (month && !month.bloqueio) podiumImage(month).then(blob => { if (active) { url = URL.createObjectURL(blob); setPreview(url); } })
      .catch(() => { if (active) setError('Falha ao preparar a imagem. Tente novamente.'); });
    return () => { active = false; if (url) URL.revokeObjectURL(url); };
  }, [month]);
  const download = async (story: boolean) => {
    if (!month || busy) return;
    setBusy(true); setError('');
    try {
      const blob = await podiumImage(month, story); const url = URL.createObjectURL(blob);
      const link = document.createElement('a'); link.href = url; link.download = `winning-wars-podio-${month.temporada}-${story ? 'story' : 'feed'}.png`;
      link.click(); window.setTimeout(() => URL.revokeObjectURL(url), 30000);
    } catch { setError('Não foi possível baixar a arte. Tente novamente.'); }
    finally { setBusy(false); }
  };
  return <section className="month-operation" aria-label="Arte do pódio">
    <h2>Arte dos campeões</h2>
    <p>Gerada a partir do resultado arquivado. Disponível também depois da virada do mês.</p>
    {error && <div role="alert">{error} <button type="button" onClick={() => setRetry(value => value + 1)}>Tentar novamente</button></div>}
    {!error && !archives.length && <p>A arte ficará disponível após o primeiro fechamento conferido.</p>}
    {!!archives.length && <label>Temporada <select value={selected} onChange={event => { setSelected(event.target.value); setError(''); }}>{archives.map(item => <option key={item.temporada} value={item.temporada}>{item.nome}</option>)}</select></label>}
    {month?.bloqueio && <p role="status">{month.bloqueio}</p>}
    {preview && <div style={{ display: 'grid', gap: 16, marginTop: 20 }}>
      <img src={preview} alt={`Pódio de ${month?.nome}`} style={{ width: '100%', maxWidth: 432, borderRadius: 16 }} />
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12 }}>
        <button className="primary-button" type="button" disabled={busy} onClick={() => download(false)}>Baixar PNG · 1080 × 1350</button>
        <button className="primary-button" type="button" disabled={busy} onClick={() => download(true)}>Baixar Story · 1080 × 1920</button>
      </div>
    </div>}
  </section>;
}
