export interface ArchivedPodium {
  temporada: string; nome: string; fechado_em: string;
  podio: Array<{ id: string; nome: string; total: number; posicao: number }>;
  bloqueio: string;
}
export async function podiumImage(data: ArchivedPodium, story = false): Promise<Blob> {
  if (data.bloqueio || data.podio.length !== 3) throw new Error('Pódio precisa de revisão.');
  await document.fonts.ready;
  const image = await new Promise<HTMLImageElement>((resolve, reject) => {
    const img = new Image(); img.onload = () => resolve(img);
    img.onerror = () => reject(new Error('Não foi possível carregar a arte.'));
    img.src = '/assets/podio-temporada-v1.png';
  });
  const canvas = document.createElement('canvas');
  canvas.width = 1080; canvas.height = story ? 1920 : 1350;
  const ctx = canvas.getContext('2d');
  if (!ctx) throw new Error('Seu navegador não conseguiu gerar a imagem.');
  ctx.fillStyle = '#180b2a'; ctx.fillRect(0, 0, canvas.width, canvas.height);
  ctx.save(); ctx.translate(0, story ? 285 : 0); ctx.scale(1080 / 1122, 1350 / 1402);
  ctx.drawImage(image, 0, 0, 1122, 1402);
  const text = (value: string, x: number, y: number, width: number, size: number, color = '#fff3cf') => {
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillStyle = color;
    do { ctx.font = `800 ${size--}px system-ui, sans-serif`; } while (ctx.measureText(value).width > width && size > 10);
    ctx.fillText(value, x, y);
  };
  text('WINNING WARS', 561, 245, 770, 64);
  text('CAMPEÕES DO MÊS', 561, 315, 730, 36);
  text(data.nome.toLocaleUpperCase('pt-BR'), 561, 365, 700, 32);
  const places = [{ x: 561, y: 650, points: 760, width: 310 }, { x: 220, y: 744, points: 831, width: 250 }, { x: 903, y: 773, points: 852, width: 250 }];
  data.podio.forEach((p, index) => {
    const place = places[index];
    text(p.nome, place.x, place.y, place.width, index === 0 ? 38 : 32);
    text(`${p.total} PONTOS`, place.x, place.points, place.width, 32, '#30133c');
  });
  text('COMPETIÇÃO MENSAL • RESULTADO OFICIAL', 561, 1320, 730, 26);
  ctx.restore();
  if (story) {
    ctx.fillStyle = '#efd387'; ctx.font = '700 32px system-ui'; ctx.textAlign = 'center';
    ctx.fillText('HONRA A QUEM FAZ A DIFERENÇA', 540, 180);
    ctx.font = '24px system-ui'; ctx.fillText('winningwars.com.br', 540, 1760);
  }
  return new Promise((resolve, reject) => canvas.toBlob(blob => blob ? resolve(blob) : reject(new Error('Falha ao exportar a imagem.')), 'image/png'));
}
