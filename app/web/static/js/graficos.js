// Gráficos em SVG, sem bibliotecas externas (funciona sem internet). Todo gráfico vem acompanhado de tabela.
import { h, formato, icone, anunciar, dialogo } from './ui.js';

const NS = 'http://www.w3.org/2000/svg';

function s(tag, atributos = {}, ...filhos) {
  const elemento = document.createElementNS(NS, tag);
  for (const [chave, valor] of Object.entries(atributos)) {
    if (valor !== undefined && valor !== null) elemento.setAttribute(chave, valor);
  }
  for (const filho of filhos.flat()) {
    if (filho === null || filho === undefined) continue;
    elemento.append(filho instanceof Node ? filho : document.createTextNode(String(filho)));
  }
  return elemento;
}

const decimal = (v, casas = 2) => (Math.abs(v) >= 10 ? v.toFixed(0) : v.toFixed(casas)).replace('.', ',');

/**
 * Linhas por época. series: [{ nome, valores: [número|null], tracejada, cor }]
 * Treino em linha contínua e validação em linha tracejada: a diferença não depende só da cor.
 * Com muitos pontos (ex.: uma linha por imagem), pontos: false desenha só a linha.
 */
export function graficoDeLinhas({ titulo, series, epocas, rotuloX = 'Época', descricao = 'Os valores estão na tabela das épocas.', pontos: comPontos = true }) {
  const largura = 520;
  const altura = 230;
  const margem = { esquerda: 46, direita: 12, topo: 14, baixo: 34 };
  const valores = series.flatMap((serie) => serie.valores).filter((v) => v !== null && v !== undefined && Number.isFinite(v));
  if (!valores.length || !epocas.length) return null;

  let minimo = Math.min(...valores);
  let maximo = Math.max(...valores);
  if (minimo === maximo) { minimo -= 0.5; maximo += 0.5; }
  const folga = (maximo - minimo) * 0.08;
  minimo -= folga; maximo += folga;

  // Faixa estreita precisa de mais casas para os rótulos do eixo não se repetirem
  const casasEixo = maximo - minimo < 0.05 ? 3 : 2;
  const x = (i) => margem.esquerda + (epocas.length === 1 ? (largura - margem.esquerda - margem.direita) / 2
    : (i * (largura - margem.esquerda - margem.direita)) / (epocas.length - 1));
  const y = (v) => margem.topo + ((maximo - v) * (altura - margem.topo - margem.baixo)) / (maximo - minimo);

  const svg = s('svg', { viewBox: `0 0 ${largura} ${altura}`, class: 'grafico', role: 'img', 'aria-label': `${titulo}. ${descricao}` });

  for (let i = 0; i <= 4; i++) {
    const valor = minimo + ((maximo - minimo) * i) / 4;
    svg.append(
      s('line', { class: 'grade', x1: margem.esquerda, x2: largura - margem.direita, y1: y(valor), y2: y(valor) }),
      s('text', { x: margem.esquerda - 6, y: y(valor) + 4, 'text-anchor': 'end', 'font-size': 11 }, decimal(valor, casasEixo)),
    );
  }

  const passo = Math.max(1, Math.ceil(epocas.length / 10));
  epocas.forEach((epoca, i) => {
    if (i % passo === 0 || i === epocas.length - 1) {
      svg.append(s('text', { x: x(i), y: altura - margem.baixo + 16, 'text-anchor': 'middle', 'font-size': 11 }, epoca));
    }
  });
  svg.append(
    s('line', { class: 'eixo', x1: margem.esquerda, x2: margem.esquerda, y1: margem.topo, y2: altura - margem.baixo }),
    s('line', { class: 'eixo', x1: margem.esquerda, x2: largura - margem.direita, y1: altura - margem.baixo, y2: altura - margem.baixo }),
    s('text', { x: (largura + margem.esquerda) / 2, y: altura - 4, 'text-anchor': 'middle', 'font-size': 12 }, rotuloX),
  );

  for (const serie of series) {
    const pontos = serie.valores.map((v, i) => (v === null || v === undefined || !Number.isFinite(v) ? null : [x(i), y(v)]));
    const caminho = pontos.reduce((texto, ponto, i) => {
      if (!ponto) return texto;
      const anterior = i > 0 && pontos[i - 1];
      return `${texto}${anterior ? 'L' : 'M'}${ponto[0].toFixed(1)},${ponto[1].toFixed(1)} `;
    }, '');
    svg.append(s('path', {
      d: caminho, fill: 'none', stroke: serie.cor, 'stroke-width': comPontos ? 2.5 : 1.5,
      'stroke-dasharray': serie.tracejada ? '7 5' : null,
    }));
    if (!comPontos) continue;
    pontos.forEach((ponto) => {
      if (!ponto) return;
      svg.append(serie.tracejada
        ? s('rect', { x: ponto[0] - 3.5, y: ponto[1] - 3.5, width: 7, height: 7, fill: '#fff', stroke: serie.cor, 'stroke-width': 2 })
        : s('circle', { cx: ponto[0], cy: ponto[1], r: 3.5, fill: serie.cor }));
    });
  }

  const legenda = h('div', { class: 'legenda-grafico', 'aria-hidden': 'true' },
    series.map((serie) => {
      const amostra = s('svg', { viewBox: '0 0 30 10' },
        s('line', { x1: 0, x2: 30, y1: 5, y2: 5, stroke: serie.cor, 'stroke-width': 3, 'stroke-dasharray': serie.tracejada ? '6 4' : null }));
      return h('span', {}, amostra, serie.nome);
    }));

  const figura = h('figure', { style: 'margin:0' }, h('figcaption', { class: 'rotulo' }, titulo), svg, legenda);
  figura.exportacao = { legenda: series.map(({ nome, cor, tracejada }) => ({ nome, cor, tracejada })) };
  return figura;
}

/**
 * Tempo médio de inferência de cada configuração: a barra é a média e o traço vai de média − desvio
 * a média + desvio padrão. O valor (ms e FPS) fica escrito ao lado de cada barra.
 * itens: [{ nome, media, desvio, fps }]
 */
export function graficoTempoInferencia({ titulo, itens, cores }) {
  const largura = 640;
  const alturaBarra = 22;
  const espaco = 12;
  const margemEsquerda = 190;
  const margemDireita = 150;
  const topo = 8;
  const alturaEixo = 34;
  const altura = topo + itens.length * (alturaBarra + espaco) + alturaEixo;
  const util = largura - margemEsquerda - margemDireita;
  const maximo = Math.max(...itens.map((item) => item.media + (item.desvio || 0)), 1) * 1.05;
  const x = (v) => margemEsquerda + (Math.max(0, v) * util) / maximo;
  const base = topo + itens.length * (alturaBarra + espaco);

  const svg = s('svg', { viewBox: `0 0 ${largura} ${altura}`, class: 'grafico', role: 'img',
    'aria-label': `${titulo}. Os mesmos valores estão na tabela abaixo.` });

  for (let i = 0; i <= 4; i++) {
    const valor = (maximo * i) / 4;
    svg.append(
      s('line', { class: 'grade', x1: x(valor), x2: x(valor), y1: topo, y2: base }),
      s('text', { x: x(valor), y: base + 15, 'text-anchor': 'middle', 'font-size': 11 }, decimal(valor, 1)),
    );
  }
  svg.append(
    s('line', { class: 'eixo', x1: margemEsquerda, x2: margemEsquerda, y1: topo, y2: base }),
    s('line', { class: 'eixo', x1: margemEsquerda, x2: margemEsquerda + util, y1: base, y2: base }),
    s('text', { x: margemEsquerda + util / 2, y: altura - 3, 'text-anchor': 'middle', 'font-size': 12 }, 'Tempo médio de inferência por imagem (ms)'),
  );

  itens.forEach((item, i) => {
    const y = topo + espaco / 2 + i * (alturaBarra + espaco);
    const meio = y + alturaBarra / 2;
    const desvio = item.desvio || 0;
    svg.append(
      s('text', { x: margemEsquerda - 8, y: meio + 4, 'text-anchor': 'end', 'font-size': 11.5 },
        item.nome.length > 28 ? `${item.nome.slice(0, 27)}…` : item.nome),
      s('rect', { x: margemEsquerda, y, width: Math.max(1, x(item.media) - margemEsquerda), height: alturaBarra, fill: cores[i % cores.length] }),
    );
    if (desvio > 0) {
      const de = x(item.media - desvio);
      const ate = x(item.media + desvio);
      svg.append(
        s('line', { x1: de, x2: ate, y1: meio, y2: meio, stroke: '#111827', 'stroke-width': 1.5 }),
        s('line', { x1: de, x2: de, y1: meio - 6, y2: meio + 6, stroke: '#111827', 'stroke-width': 1.5 }),
        s('line', { x1: ate, x2: ate, y1: meio - 6, y2: meio + 6, stroke: '#111827', 'stroke-width': 1.5 }),
      );
    }
    svg.append(s('text', { x: x(item.media + desvio) + 8, y: meio + 4, 'font-size': 11.5, 'font-weight': 600 },
      `${decimal(item.media, 1)} ms · ${decimal(item.fps, 1)} FPS`));
  });

  const nota = 'A barra é a média; o traço preto vai de média − desvio padrão a média + desvio padrão.';
  const figura = h('figure', { style: 'margin:0' }, h('figcaption', { class: 'rotulo' }, titulo), svg,
    h('p', { class: 'pequeno suave' }, nota));
  figura.exportacao = { nota };
  return figura;
}

// Propriedades que vêm do CSS e precisam ir junto no arquivo (a imagem baixada não enxerga o estilo.css)
const PROPRIEDADES_EXPORTADAS = ['fill', 'stroke', 'stroke-width', 'stroke-dasharray', 'font-family', 'font-size', 'font-weight'];

/**
 * Baixa um gráfico (a figura devolvida por graficoDeLinhas ou graficoTempoInferencia) como PNG, com o
 * título, a legenda e a nota da tela, em fundo branco. escala: pixels por unidade do viewBox.
 */
export function baixarGraficoPng(figura, nomeArquivo, escala = 3) {
  const original = figura.querySelector('svg.grafico');
  const [, , largura, alturaGrafico] = original.getAttribute('viewBox').split(/\s+/).map(Number);
  const { legenda = [], nota = null } = figura.exportacao || {};
  const titulo = figura.querySelector('figcaption')?.textContent || '';
  const fonte = getComputedStyle(original.querySelector('text') || original).fontFamily;
  const corTexto = getComputedStyle(original.querySelector('text') || original).fill || '#1b1f27';

  const copia = original.cloneNode(true);
  const elementosOriginais = [original, ...original.querySelectorAll('*')];
  const elementosCopia = [copia, ...copia.querySelectorAll('*')];
  elementosOriginais.forEach((elemento, i) => {
    const estilo = getComputedStyle(elemento);
    for (const propriedade of PROPRIEDADES_EXPORTADAS) {
      const valor = estilo.getPropertyValue(propriedade);
      if (valor) elementosCopia[i].style.setProperty(propriedade, valor);
    }
  });

  // Mede os nomes da legenda para quebrar a linha quando não couberem
  const medidor = document.createElement('canvas').getContext('2d');
  medidor.font = `12px ${fonte}`;
  const margem = 10;
  const alturaTitulo = 30;
  const linhasLegenda = [];
  let atual = [];
  let ocupado = margem;
  for (const item of legenda) {
    const larguraItem = 30 + 6 + medidor.measureText(item.nome).width + 18;
    if (atual.length && ocupado + larguraItem > largura - margem) {
      linhasLegenda.push(atual);
      atual = [];
      ocupado = margem;
    }
    atual.push({ ...item, x: ocupado });
    ocupado += larguraItem;
  }
  if (atual.length) linhasLegenda.push(atual);
  const alturaLegenda = linhasLegenda.length * 20 + (linhasLegenda.length ? 6 : 0);
  const alturaNota = nota ? 22 : 0;
  const altura = alturaTitulo + alturaGrafico + alturaLegenda + alturaNota + margem;

  const texto = (atributos, conteudo) => s('text', { 'font-family': fonte, fill: corTexto, ...atributos }, conteudo);
  const exportado = s('svg', { xmlns: NS, width: largura, height: altura, viewBox: `0 0 ${largura} ${altura}` },
    s('rect', { x: 0, y: 0, width: largura, height: altura, fill: '#ffffff' }),
    texto({ x: margem, y: 20, 'font-size': 14, 'font-weight': 700 }, titulo));

  copia.setAttribute('x', 0);
  copia.setAttribute('y', alturaTitulo);
  copia.setAttribute('width', largura);
  copia.setAttribute('height', alturaGrafico);
  exportado.append(copia);

  linhasLegenda.forEach((linha, i) => {
    const y = alturaTitulo + alturaGrafico + 14 + i * 20;
    for (const item of linha) {
      exportado.append(
        s('line', { x1: item.x, x2: item.x + 30, y1: y - 4, y2: y - 4, stroke: item.cor, 'stroke-width': 3,
          'stroke-dasharray': item.tracejada ? '6 4' : null }),
        texto({ x: item.x + 36, y, 'font-size': 12 }, item.nome),
      );
    }
  });
  if (nota) {
    exportado.append(texto({ x: margem, y: altura - margem - 4, 'font-size': 11, fill: '#5b6472' }, nota));
  }

  const xml = new XMLSerializer().serializeToString(exportado);
  const urlSvg = URL.createObjectURL(new Blob([xml], { type: 'image/svg+xml;charset=utf-8' }));

  return new Promise((resolver, rejeitar) => {
    const imagem = new Image();
    imagem.onerror = () => { URL.revokeObjectURL(urlSvg); rejeitar(new Error('Não foi possível desenhar o gráfico para baixar.')); };
    imagem.onload = () => {
      const canvas = document.createElement('canvas');
      canvas.width = Math.round(largura * escala);
      canvas.height = Math.round(altura * escala);
      const contexto = canvas.getContext('2d');
      contexto.scale(escala, escala);
      contexto.drawImage(imagem, 0, 0, largura, altura);
      URL.revokeObjectURL(urlSvg);

      canvas.toBlob((png) => {
        if (!png) { rejeitar(new Error('Não foi possível gerar o arquivo PNG.')); return; }
        const urlPng = URL.createObjectURL(png);
        const link = h('a', { href: urlPng, download: nomeArquivo, style: 'display:none' });
        document.body.append(link);
        link.click();
        link.remove();
        setTimeout(() => URL.revokeObjectURL(urlPng), 1000);
        resolver();
      }, 'image/png');
    };
    imagem.src = urlSvg;
  });
}

// Gráfico com o botão "Baixar gráfico (PNG)" logo abaixo
export function comBotaoBaixar(figura, nomeArquivo) {
  const botao = h('button', { type: 'button', class: 'botao botao-secundario botao-pequeno' }, icone('baixar'), ' Baixar gráfico (PNG)');
  botao.addEventListener('click', async () => {
    botao.disabled = true;
    try {
      await baixarGraficoPng(figura, nomeArquivo);
      anunciar(`Gráfico baixado: ${nomeArquivo}`);
    } catch (erro) {
      await dialogo({ tipo: 'falha', titulo: 'Não foi possível baixar o gráfico', corpo: h('p', {}, erro.message),
        acoes: [{ rotulo: 'Entendi', valor: 'ok', primaria: true }] });
    } finally {
      botao.disabled = false;
    }
  });
  return h('div', {}, figura, h('div', { class: 'linha', style: 'margin-top:.4rem' }, botao));
}

export const CORES_SERIES = ['#1d4ed8', '#b45309', '#047857', '#7c3aed', '#be123c'];
