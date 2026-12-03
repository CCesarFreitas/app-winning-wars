import type { ClanStats } from './api';

export function ClanWarStats({ stats, loading }: { stats?: ClanStats; loading: boolean }) {
  const pending = stats?.carregando || (!stats && loading);
  const value = (number: number | null | undefined) => pending ? 'Consultando…' : number == null ? 'Não disponível' : number.toLocaleString('pt-BR');
  return <div className="clan-war-stats">
    <small>GUERRAS COMUNS · FORA DA CWL</small>
    <div><span>🔥 Sequência atual <strong>{value(stats?.sequencia)}</strong></span><span>🏆 Guerras vencidas <strong>{value(stats?.vitorias)}</strong></span></div>
    {stats?.consultado_em && <time dateTime={stats.consultado_em}>Consulta: {new Date(stats.consultado_em).toLocaleString('pt-BR', { timeZone: 'America/Sao_Paulo', day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' })} · Brasília</time>}
  </div>;
}
