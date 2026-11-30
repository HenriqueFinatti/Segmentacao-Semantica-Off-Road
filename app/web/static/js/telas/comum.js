// Peças repetidas entre telas: escolha de configurações, métricas resumidas e endereços dos arquivos da sessão.
import { h, formato, conjuntoTexto } from '../ui.js';

export function metricasCurtas(teste) {
  if (!teste) return h('span', { class: 'suave' }, 'Sem métricas no conjunto de teste.');
  const m = teste.metricas;
  return h('span', {}, `No conjunto de teste: IoU médio ${formato.metrica(m.miou)} · IoU da classe Trilha ${formato.metrica(m.iou_trilha)} · `
    + `acurácia ${formato.metrica(m.acuracia)}`);
}

/**
 * Lista de configurações para escolher (O03.1 e O06.1).
 * extras(config) devolve texto adicional por configuração.
 */
export function seletorDeConfiguracoes(configuracoes, { nome, multiplo = true, selecionadas = [], extras, rotulo } = {}) {
  const grupo = h('div', { class: 'lista-configuracoes', role: multiplo ? 'group' : 'radiogroup', 'aria-label': rotulo || 'Configurações' });

  for (const configuracao of configuracoes) {
    const id = `${nome}-${configuracao.id}`;
    const entrada = h('input', {
      type: multiplo ? 'checkbox' : 'radio', name: nome, value: configuracao.id, id,
      checked: selecionadas.includes(configuracao.id),
    });
    grupo.append(h('label', { class: 'item-configuracao', for: id },
      entrada,
      h('span', {},
        h('span', { class: 'nome' }, configuracao.nome),
        h('span', { class: 'descricao', style: 'display:block' }, configuracao.descricao),
        h('span', { class: 'metricas-curtas', style: 'display:block' }, metricasCurtas(configuracao.teste)),
        configuracao.teste ? h('span', { class: 'pequeno suave', style: 'display:block' }, conjuntoTexto(configuracao.teste.conjunto)) : null,
        extras ? extras(configuracao) : null)));
  }

  return {
    elemento: grupo,
    valores: () => [...grupo.querySelectorAll('input:checked')].map((entrada) => entrada.value),
  };
}

// Tempo de inferência (tela Desempenho e gráfico de cada vídeo da sessão)
const umaCasa = new Intl.NumberFormat('pt-BR', { minimumFractionDigits: 1, maximumFractionDigits: 1 });
export const msTexto = (valor) => (valor === null || valor === undefined ? '—' : `${umaCasa.format(valor)} ms`);
export const fpsTexto = (valor) => (valor === null || valor === undefined ? '—' : umaCasa.format(valor));
export const dispositivoTexto = (valor) => valor || 'não registrado';

/**
 * Tabela do resumo do tempo de inferência, uma coluna por item.
 * colunas: [{ nome, tempo: { media_ms, mediana_ms, desvio_ms, minimo_ms, maximo_ms, p95_ms, fps, imagens, dispositivo } }]
 */
export function tabelaTempos(colunas, { titulo, rotuloContagem = 'Imagens medidas' } = {}) {
  const linhas = [
    ['Média', (t) => msTexto(t.media_ms)],
    ['Mediana', (t) => msTexto(t.mediana_ms)],
    ['Desvio padrão', (t) => msTexto(t.desvio_ms)],
    ['Mínimo', (t) => msTexto(t.minimo_ms)],
    ['Máximo', (t) => msTexto(t.maximo_ms)],
    ['P95', (t) => msTexto(t.p95_ms)],
    ['FPS (1000 / média)', (t) => fpsTexto(t.fps)],
    [rotuloContagem, (t) => formato.inteiro(t.imagens)],
    ['Dispositivo', (t) => dispositivoTexto(t.dispositivo)],
  ];
  return h('div', { class: 'tabela-rolagem' }, h('table', {},
    titulo ? h('caption', { class: 'oculto-visual' }, titulo) : null,
    h('thead', {}, h('tr', {}, h('th', {}, 'Métrica'), colunas.map((c) => h('th', { class: 'numero', scope: 'col' }, c.nome)))),
    h('tbody', {}, linhas.map(([rotulo, valor]) => h('tr', {},
      h('th', { scope: 'row' }, rotulo),
      colunas.map((c) => h('td', { class: 'numero' }, valor(c.tempo))))))));
}

export function rotuloImagem(imagem) {
  if (imagem.origem === 'quadro') return `Quadro ${imagem.quadro} do vídeo ${imagem.video}`;
  return imagem.nome_original || imagem.nome;
}

export function tarefaDe(estado, alvo) {
  return (estado?.tarefas || []).find((tarefa) => Object.entries(alvo).every(([chave, valor]) => tarefa.alvo?.[chave] === valor));
}

export function urlImagem(sessaoId, nome) {
  return `/api/sessoes/${encodeURIComponent(sessaoId)}/imagens/${encodeURIComponent(nome)}`;
}

export function urlMascara(sessaoId, configuracaoId, nome) {
  return `/api/sessoes/${encodeURIComponent(sessaoId)}/mascaras/${encodeURIComponent(configuracaoId)}/${encodeURIComponent(nome)}`;
}

export function urlSobreposicao(sessaoId, configuracaoId, nome) {
  return `/api/sessoes/${encodeURIComponent(sessaoId)}/sobreposicoes/${encodeURIComponent(configuracaoId)}/${encodeURIComponent(nome)}`;
}

// Execuções concluídas da sessão (com resultado para mostrar)
export function configuracoesExecutadas(sessao) {
  return Object.entries(sessao.execucoes)
    .filter(([, execucao]) => (execucao.concluidas || []).length > 0)
    .map(([id]) => ({ id, nome: sessao.configuracoes[id]?.nome || id }));
}

export function temMascara(sessao, configuracaoId, nome) {
  return (sessao.execucoes[configuracaoId]?.concluidas || []).includes(nome);
}

// Imagens com resultado em pelo menos uma configuração (as deixadas de fora não aparecem nos resultados)
export function imagensComResultado(sessao) {
  const execucoes = Object.values(sessao.execucoes);
  return sessao.imagens.filter((imagem) => execucoes.some((e) => (e.concluidas || []).includes(imagem.nome)));
}
