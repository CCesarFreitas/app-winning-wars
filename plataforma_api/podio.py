"""Arte baseada exclusivamente no arquivo de temporadas fechadas."""
from .conteudo import _linhas_planilha, _registros

def projetar_podios(historico, temporadas):
    saida=[]
    for t in _registros(temporadas):
        if t.get('Status','').casefold() != 'fechada':
            continue
        rows=[r for r in _registros(historico) if r.get('TemporadaID')==t['TemporadaID']]
        players=[]
        for r in rows:
            players.append({'id':r['JogadorID'],'nome':r['Jogador'], 'total':int(r['Total']), 'posicao':int(r['Posicao'])})
        players.sort(key=lambda r:r['posicao'])
        reason=''
        if len(players)<3 or len({p['id'] for p in players})!=len(players):
            reason='Arquivo insuficiente ou duplicado; revisar antes de divulgar.'
        elif [p['posicao'] for p in players[:3]]!=[1,2,3]:
            reason='Posições do pódio precisam de revisão.'
        elif any(p['total'] < 0 or not p['nome'].strip() for p in players) or any(a['total'] < b['total'] for a,b in zip(players, players[1:])):
            reason='Pontuação ou classificação inconsistente; revisão necessária.'
        elif any(sum(q['total']==p['total'] for q in players)>1 for p in players[:3]):
            reason='Empate envolvendo o pódio. Confirme a premiação antes de gerar a arte.'
        elif [p['nome'] for p in players[:3]]!=[t.get(k) for k in ('Primeiro','Segundo','Terceiro')]:
            reason='Vencedores divergem do registro da temporada; revisão necessária.'
        saida.append({'temporada':t['TemporadaID'],'nome':t['MesAno'],'fechado_em':t.get('FechadaEm'), 'podio':players[:3], 'bloqueio':reason})
    return {'temporadas':sorted(saida,key=lambda t:t['temporada'],reverse=True)}

def obter_podios():
    return projetar_podios(_linhas_planilha('HistoricoMensal',0),_linhas_planilha('Temporadas',0))
