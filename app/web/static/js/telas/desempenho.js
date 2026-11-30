// Comparar o desempenho: escolher as configurações treinadas e gerar o gráfico do tempo de inferência
// medido no conjunto de teste (a avaliação roda ao fim de cada treino e guarda o tempo de cada imagem).
import { api, ErroApi } from '../api.js';
import { h, limpar, cabecalho, mensagem, dialogo, falhaDaApi, anunciar, formato, conjuntoTexto, exigir } from '../ui.js';
import { graficoDeLinhas, graficoTempoInferencia, comBotaoBaixar, CORES_SERIES } from '../graficos.js';
import { msTexto, fpsTexto, dispositivoTexto, tabelaTempos } from './comum.js';

function resumoNaLista(configuracao) {
  const tempo = configuracao.teste?.tempo_inferencia;
  if (tempo) {
    return `Tempo de inferência no teste: média ${msTexto(tempo.media_ms)} (${fpsTexto(tempo.fps)} FPS) · ${dispositivoTexto(tempo.dispositivo)}`;
  }
  if (configuracao.teste?.metricas?.tempo_inferencia_ms != null) {
    return `Tempo de inferência no teste: média ${msTexto(configuracao.teste.metricas.tempo_inferencia_ms)}`;
  }
  return 'Sem tempo de inferência registrado';
}

export async function render(main, _p, consulta) {
  const configuracoes = await api.get('/api/configuracoes');
  const disponiveis = configuracoes.filter((c) => c.disponivel);
  const pedidas = (consulta.get('configuracoes') || '').split(',').filter(Boolean);
  const estado = { selecionadas: pedidas.filter((id) => disponiveis.some((c) => c.id === id)) };

  const escolha = h('div', {});
  const resultado = h('div', { id: 'resultado-desempenho' });
  limpar(main, cabecalho('Comparar o desempenho',
    'Selecione as configurações e gere o gráfico do tempo de inferência no conjunto de teste.'),
  escolha, resultado);

  if (!disponiveis.length) {
    limpar(escolha, mensagem('neutra', h('p', {}, 'Ainda não há configuração treinada para comparar.')));
    return null;
  }

  function desenharEscolha() {
    const lista = h('div', { class: 'lista-configuracoes', role: 'group', 'aria-label': 'Configurações' },
      disponiveis.map((c) => {
        const idCampo = `desempenho-${c.id}`;
        return h('label', { class: 'item-configuracao', for: idCampo },
          h('input', { type: 'checkbox', id: idCampo, value: c.id, checked: estado.selecionadas.includes(c.id),
            onchange: (e) => {
              estado.selecionadas = e.target.checked ? [...estado.selecionadas, c.id] : estado.selecionadas.filter((x) => x !== c.id);
            } }),
          h('span', {},
            h('span', { class: 'nome' }, c.nome),
            h('span', { class: 'descricao', style: 'display:block' }, c.descricao),
            h('span', { class: 'pequeno', style: 'display:block' }, resumoNaLista(c))));
      }));

    const botao = h('button', { type: 'submit', class: 'botao' }, 'Gerar gráfico de inferência');
    const form = h('form', { class: 'cartao', novalidate: true, onsubmit: (e) => { e.preventDefault(); gerar(); } },
      h('h2', {}, 'Configurações'),
      h('div', { 'data-campo': 'configuracoes' }, lista),
      h('div', { class: 'linha', style: 'margin-top:.75rem' }, botao));
    limpar(escolha, form);
    exigir(form, botao, [{ campo: 'configuracoes', valido: () => estado.selecionadas.length > 0 }]);
  }

  async function gerar() {
    if (!estado.selecionadas.length) return;
    // Mantém a ordem da lista, não a ordem em que as caixas foram marcadas
    const ids = disponiveis.map((c) => c.id).filter((id) => estado.selecionadas.includes(id));

    try {
      const dados = await api.post('/api/desempenho/inferencia', { configuracoes: ids });
      desenharResultado(dados);
      resultado.querySelector('h2')?.focus();
    } catch (erro) {
      if (!(erro instanceof ErroApi)) throw erro;
      if (erro.dados?.ruptura === 'sem_tempo_inferencia') {
        await semTempo(erro.dados.configuracoes);
      } else {
        await falhaDaApi(erro, 'Não foi possível gerar o gráfico');
      }
    }
  }

  // Configurações avaliadas antes de o tempo por imagem ser guardado (ou nunca avaliadas): oferece avaliar agora
  async function semTempo(faltantes) {
    const escolhaDialogo = await dialogo({
      tipo: 'falha', titulo: 'Configuração sem tempo de inferência',
      corpo: h('div', {},
        faltantes.map((c) => h('p', {}, `A configuração ${c.nome} ainda não tem o tempo de inferência por imagem guardado.`)),
        h('p', {}, 'O tempo é medido na avaliação no conjunto de teste, que roda ao fim de cada treino. '
          + 'Avalie de novo essas configurações e gere o gráfico quando a avaliação terminar.')),
      acoes: [{ rotulo: 'Cancelar', valor: 'cancelar' }, { rotulo: 'Avaliar no conjunto de teste', valor: 'avaliar', primaria: true }],
    });
    if (escolhaDialogo !== 'avaliar') return;

    try {
      await api.post('/api/datasets/avaliar', { configuracoes: faltantes.map((c) => c.id) });
    } catch (erro) {
      if (!(erro instanceof ErroApi)) throw erro;
      await falhaDaApi(erro, 'Não foi possível pedir a avaliação');
      return;
    }
    const texto = 'Avaliação na fila. Quando terminar, gere o gráfico de novo; o andamento aparece na tela Datasets.';
    limpar(resultado, mensagem('ok', h('p', {}, texto)));
    anunciar(texto);
  }

  function desenharResultado(dados) {
    const lista = dados.configuracoes;
    const cores = lista.map((_, i) => CORES_SERIES[i % CORES_SERIES.length]);

    const barras = graficoTempoInferencia({
      titulo: 'Tempo médio de inferência por imagem no conjunto de teste',
      cores,
      itens: lista.map((c) => ({ nome: c.nome, media: c.tempo_inferencia.media_ms, desvio: c.tempo_inferencia.desvio_ms, fps: c.tempo_inferencia.fps })),
    });

    const maiorConjunto = Math.max(...lista.map((c) => c.tempos_ms.length));
    const linhas = graficoDeLinhas({
      titulo: 'Tempo de inferência de cada imagem (ms)',
      rotuloX: 'Imagem do conjunto de teste',
      descricao: 'O resumo dos valores está na tabela abaixo.',
      pontos: false,
      epocas: Array.from({ length: maiorConjunto }, (_, i) => i + 1),
      series: lista.map((c, i) => ({ nome: c.nome, valores: c.tempos_ms, cor: cores[i] })),
    });

    const data = new Date().toISOString().slice(0, 10);
    const avisos = [];
    if (lista.length > 1 && !dados.mesmo_dispositivo) {
      avisos.push(mensagem('alerta', h('p', {}, 'Estes tempos não foram todos medidos no mesmo computador (ou o computador não foi registrado). '
        + 'O tempo de inferência depende do hardware; compare com cuidado.')));
    }
    if (lista.length > 1 && !dados.conjuntos_iguais) {
      avisos.push(mensagem('alerta', h('p', {}, 'Estas configurações foram avaliadas em conjuntos de teste diferentes.')));
    }

    limpar(resultado, h('div', { class: 'cartao' },
      h('h2', { tabindex: '-1' }, 'Gráfico de inferência'),
      h('p', { class: 'pequeno suave' }, 'Tempo só do modelo (forward + argmax), uma imagem por vez (batch 1), medido na avaliação no conjunto de teste.'),
      avisos,
      comBotaoBaixar(barras, `tempo_inferencia_media_${data}.png`),
      h('div', { style: 'margin-top:1.25rem' }, comBotaoBaixar(linhas, `tempo_inferencia_por_imagem_${data}.png`)),
      h('h3', { style: 'margin-top:1.25rem' }, 'Valores'),
      tabelaTempos(lista.map((c) => ({ nome: c.nome, tempo: c.tempo_inferencia })),
        { titulo: 'Tempo de inferência de cada configuração no conjunto de teste' }),
      h('ul', { class: 'pequeno suave', style: 'margin-top:.5rem' },
        lista.map((c) => h('li', {}, `${c.nome}: ${conjuntoTexto(c.conjunto)}, avaliada em ${formato.data(c.avaliado_em)}.`)))));
  }

  desenharEscolha();
  if (estado.selecionadas.length) await gerar();
  return null;
}
