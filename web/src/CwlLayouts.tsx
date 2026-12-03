import { useCallback, useEffect, useState, type ReactNode } from 'react';
import { Link } from 'react-router-dom';
import { api } from './api';
import { useAdmin } from './AdminContext';
import { ErrorState, Loading, PageHeader } from './components';
import { TownHallImage } from './TownHallImage';
import { temporadaLabel } from './format';
import type { LayoutEntry } from './types';
import './cwl.css';

export interface CwlMember { tag: string; nome: string; cv: number }
export interface CwlReservation { layout_id: string; player_tag: string; nome: string; reserva_id: string; criado_em: string }
export interface CwlData {
  edicao: string; membros: CwlMember[]; membros_consultados_em: string;
  layouts: (LayoutEntry & { id: string })[]; reservas: CwlReservation[];
}
export interface CwlChoice { pedido_id: string; edicao: string; layout_id: string; player_tag: string; reserva_anterior: string | null }

export function CwlTabs() {
  return <nav className="cwl-tabs" aria-label="Tipos de layouts de guerra"><Link to="/layouts/guerra">Guerra normal</Link><Link to="/layouts/cwl">Layout CWL</Link></nav>;
}

export function CwlLayouts({ publisher }: { publisher: (cv: number, refresh: () => void) => ReactNode }) {
  const { session } = useAdmin();
  const [data, setData] = useState<CwlData | null>(null);
  const [cv, setCv] = useState(19);
  const [filter, setFilter] = useState('all');
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [loading, setLoading] = useState(true);
  const [choices, setChoices] = useState<Record<string, string>>({});
  const [identified, setIdentified] = useState<Record<string, string>>({});
  const [pending, setPending] = useState<{ payload: CwlChoice; nome: string; previous: boolean } | null>(null);
  const [release, setRelease] = useState<CwlReservation | null>(null);
  const [reason, setReason] = useState('');
  const [busy, setBusy] = useState(false);
  const [remove, setRemove] = useState<(LayoutEntry & { id: string }) | null>(null);
  const load = useCallback(async () => {
    try { const result = await api.cwlLayouts(); setData(result); setError(''); }
    catch (e) { setError(e instanceof Error ? e.message : 'Falha ao consultar layouts CWL.'); }
    finally { setLoading(false); }
  }, []);
  useEffect(() => { void load(); const timer = window.setInterval(() => { if (!document.hidden) void load(); }, 30000); return () => window.clearInterval(timer); }, [load]);
  useEffect(() => {
    const escape = (e: KeyboardEvent) => { if (e.key === 'Escape' && !busy) { setPending(null); setRelease(null); setRemove(null); } };
    window.addEventListener('keydown', escape); return () => window.removeEventListener('keydown', escape);
  }, [busy]);
  const submit = async () => {
    if (!pending || busy) return;
    setBusy(true); setError('');
    try {
      await api.cwlReserve(pending.payload);
      setIdentified(old => ({ ...old, [pending.payload.layout_id]: pending.payload.pedido_id }));
      setNotice(`Layout escolhido para ${pending.nome}. Agora copie a base e ative-a no jogo.`); setPending(null); await load();
    } catch (e) { await load(); setError(e instanceof Error ? e.message : 'Falha ao reservar. Confira a lista antes de repetir.'); }
    finally { setBusy(false); }
  };
  const releaseReservation = async () => {
    if (!release || !data || reason.trim().length < 3 || busy) return;
    setBusy(true); setError('');
    try {
      await api.cwlRelease({ pedido_id: crypto.randomUUID(), edicao: data.edicao, reserva_id: release.reserva_id, motivo: reason.trim() });
      setRelease(null); setNotice('Reserva liberada e registrada no histórico administrativo.'); await load();
    } catch (e) { await load(); setError(e instanceof Error ? e.message : 'Falha ao liberar reserva.'); }
    finally { setBusy(false); }
  };
  const deleteLayout = async () => {
    if (!remove || busy) return;
    setBusy(true); setError('');
    try { await api.adminLayoutDelete('CWL', Number(remove.cv.replace('CV ', '')), remove.link); setRemove(null); setNotice('Layout CWL excluído e conferido.'); await load(); }
    catch (e) { setError(e instanceof Error ? e.message : 'Falha ao excluir layout.'); }
    finally { setBusy(false); }
  };
  const reservations = new Map(data?.reservas.map(r => [r.layout_id, r]) || []);
  const layouts = (data?.layouts || []).filter(l => l.cv === `CV ${cv}`);
  const visible = layouts.filter(l => filter === 'all' || (filter === 'free' ? !reservations.has(l.id) : reservations.has(l.id)));
  return <div className="page cwl-page">
    <PageHeader eyebrow="Arsenal de bases · Liga de Clãs" title="Layout CWL" description="Uma defesa para cada vila. Confira as escolhas do clã e reserve sua base para esta Liga." />
    <CwlTabs />
    {loading && <Loading label="Consultando layouts e vilas CV 18 e CV 19…" />}
    {error && <ErrorState message={error} onRetry={() => void load()} />}
    {notice && <div className="admin-success" role="status">{notice}</div>}
    {data && <>
      <section className="cwl-intro"><div><small>EDIÇÃO CWL</small><strong>{temporadaLabel(data.edicao)}</strong></div><p>Identifique sua vila e confirme a escolha para liberar o link. <b>Sem login.</b><br /><small>A escolha identifica a vila informada; não comprova quem fez a reserva.</small></p><button className="secondary-button" onClick={() => void load()}>Atualizar escolhas</button></section>
      <div className="cv-selector" role="group" aria-label="Centro de Vila">{[19, 18].map(value => <button key={value} className={cv === value ? 'active' : ''} onClick={() => setCv(value)}><TownHallImage cv={value} alt="" /><span>CV {value}</span></button>)}</div>
      {session.autenticado && publisher(cv, () => void load())}
      <div className="cwl-summary"><span><b>{layouts.filter(l => !reservations.has(l.id)).length}</b> disponíveis</span><span><b>{layouts.filter(l => reservations.has(l.id)).length}</b> já escolhidos</span><label>Mostrar <select value={filter} onChange={e => setFilter(e.target.value)}><option value="all">Todos os layouts</option><option value="free">Somente disponíveis</option><option value="taken">Já escolhidos</option></select></label></div>
      <div className="layout-grid">{visible.map(layout => {
        const reservation = reservations.get(layout.id);
        const canCopy = !!reservation && identified[layout.id] === reservation.reserva_id;
        return <article className={`layout-card cwl-card ${reservation ? 'cwl-taken' : ''}`} key={layout.id}>
          <div className="layout-image">{layout.imagem_url ? <a href={layout.imagem_url} target="_blank" rel="noreferrer" aria-label="Ampliar imagem do layout"><img src={layout.imagem_url} alt={`Layout CWL ${layout.cv}`} loading="lazy" /></a> : <TownHallImage cv={cv} alt="" />}<span className="cwl-badge">{reservation ? 'JÁ ESCOLHIDO' : 'DISPONÍVEL'}</span></div>
          <div className="layout-card-body"><small>{layout.cv} · CWL</small><p>{layout.descricao || 'Base para a Liga de Clãs'}</p>
            <div className="cwl-owner">{reservation ? <><strong>{reservation.nome}</strong><span>{reservation.player_tag} · nesta edição</span></> : <span>Disponível para uma vila do clã</span>}</div>
            {!reservation ? <><label className="cwl-member-label">Qual vila vai usar este layout?<select aria-label={`Selecionar vila para ${layout.descricao || layout.cv}`} value={choices[layout.id] || ''} onChange={e => setChoices(old => ({ ...old, [layout.id]: e.target.value }))} disabled={busy}><option value="">Selecione sua vila…</option>{[19,18].map(level => <optgroup key={level} label={`Centro de Vila ${level}`}>{data.membros.filter(m => m.cv === level).map(m => <option key={m.tag} value={m.tag}>{m.nome} · {m.tag}{data.reservas.some(r => r.player_tag === m.tag) ? ' · já tem escolha' : ''}</option>)}</optgroup>)}</select></label>
              <button className="primary-button" disabled={!choices[layout.id] || busy} onClick={() => {
                const member = data.membros.find(m => m.tag === choices[layout.id]); if (!member) return;
                const previous = data.reservas.find(r => r.player_tag === member.tag);
                setPending({ nome: `${member.nome} · ${member.tag}`, previous: !!previous, payload: { pedido_id: crypto.randomUUID(), edicao: data.edicao, layout_id: layout.id, player_tag: member.tag, reserva_anterior: previous?.reserva_id || null } }); setError('');
              }}>Confirmar escolha</button></> : <button className="secondary-button" disabled>✓ Layout já escolhido</button>}
            {canCopy ? <a className="primary-button" href={layout.link} target="_blank" rel="noreferrer">Copiar layout no Clash ↗</a> : reservation ? <>
              <label className="cwl-member-label">Identifique a vila responsável para acessar o link<select aria-label="Identificar vila responsável" value={choices[layout.id] || ''} onChange={e => setChoices(old => ({ ...old, [layout.id]: e.target.value }))} disabled={busy}><option value="">Selecione a vila…</option><option value={reservation.player_tag}>{reservation.nome} · {reservation.player_tag}</option></select></label>
              <button className="primary-button" disabled={busy || choices[layout.id] !== reservation.player_tag} onClick={() => setIdentified(old => ({ ...old, [layout.id]: reservation.reserva_id }))}>Confirmar vila e liberar link</button>
            </> : <small className="cwl-link-locked">🔒 Selecione a vila e confirme a escolha para acessar o link.</small>}

            {session.autenticado && <button className="cwl-admin-action" onClick={() => { if (reservation) { setRelease(reservation); setReason(''); } else setRemove(layout); }} disabled={busy}>{reservation ? 'Admin · liberar reserva' : 'Admin · excluir layout'}</button>}
          </div>
        </article>;
      })}</div>
      {!visible.length && <div className="state-card"><strong>Nenhum layout CWL neste filtro</strong><span>{layouts.length ? 'Altere o filtro para ver as bases.' : `Os admins ainda não publicaram bases CWL para CV ${cv}.`}</span></div>}
      <p className="cwl-footnote">Uma reserva por vila e por layout em cada edição mensal. Trocar de base libera a anterior. Na próxima edição, as escolhas recomeçam e o histórico é preservado. Reservar não instala o layout no jogo. Para corrigir uma escolha indevida, fale com um admin.</p>
    </>}
    {(pending || release || remove) && <div className="cwl-modal-backdrop"><section className="cwl-modal" role="dialog" aria-modal="true" aria-labelledby="cwl-confirm-title">
      <h2 id="cwl-confirm-title">{pending ? 'Confirmar escolha da vila' : release ? 'Liberar reserva' : 'Excluir layout CWL'}</h2>
      {pending && <><strong>{pending.nome}</strong><p>{pending.previous ? 'Esta vila já tem uma reserva. Confirmar a troca liberará a base anterior.' : 'Este layout ficará identificado com a vila selecionada nesta edição da CWL.'}</p><p>Confira o nome e a tag antes de confirmar.</p></>}
      {release && <><p>Você vai liberar a base escolhida por <b>{release.nome}</b> ({release.player_tag}).</p><label>Motivo<input autoFocus maxLength={300} value={reason} onChange={e => setReason(e.target.value)} placeholder="Informe o motivo da liberação" /></label></>}
      {remove && <p>A base será removida da galeria CWL. A imagem externa e o histórico de reservas serão preservados.</p>}
      {error && <p role="alert" className="form-error">{error}</p>}
      <div className="cwl-modal-actions"><button className="secondary-button" disabled={busy} onClick={() => { setPending(null); setRelease(null); setRemove(null); }}>Cancelar</button><button autoFocus={!release} className="primary-button" disabled={busy || (!!release && reason.trim().length < 3)} onClick={() => void (pending ? submit() : release ? releaseReservation() : deleteLayout())}>{busy ? 'Conferindo…' : pending ? pending.previous ? 'Confirmar troca' : 'Confirmar escolha' : release ? 'Liberar reserva' : 'Excluir layout'}</button></div>
    </section></div>}
  </div>;
}
