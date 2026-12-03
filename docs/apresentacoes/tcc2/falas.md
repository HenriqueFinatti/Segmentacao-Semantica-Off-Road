# Roteiro de falas — Apresentação do TCC II

**Segmentação Semântica e Navegação Autônoma Aplicadas a Veículos Off-Road**

- Tempo total: 15 minutos.
- Falas: cerca de 11 minutos, num ritmo calmo de aproximadamente 130 palavras por minuto.
- Vídeos: cerca de 3 a 4 minutos no total.
- A divisão entre os apresentadores ainda está em aberto. Preencha o campo **Quem fala** de cada slide.
- Os trechos entre colchetes são indicações de ação, não falas.

---

## Slide 1 — Capa
**Quem fala:** ___ · **Tempo:** ~15 s

Boa noite. Nós somos Henrique Finatti, Mateus Marana Assuena e Tiago Fagundes, com orientação do professor Isaac Jesus da Silva. Hoje vamos apresentar o nosso Trabalho de Conclusão de Curso: Segmentação Semântica e Navegação Autônoma Aplicadas a Veículos Off-Road.

---

## Slide 2 — Contexto e motivação
**Quem fala:** ___ · **Tempo:** ~45 s

Para dirigir sozinho, um veículo autônomo precisa primeiro entender o ambiente e decidir por onde pode seguir. Em ruas e estradas isso já é bem estudado, porque existem faixas, guias e sinalização. Fora da estrada, nada disso existe: o terreno é irregular, a trilha se mistura com a vegetação e as sombras mudam a aparência do caminho o tempo todo. Além disso, essa decisão precisa acontecer em tempo real, a cada quadro da câmera.

A figura mostra a ideia do trabalho: a partir de uma imagem, o modelo produz uma máscara indicando onde está a trilha. A aplicação que motivou o projeto são os veículos da equipe Baja da FEI.

---

## Slide 3 — Objetivo
**Quem fala:** ___ · **Tempo:** ~40 s

O nosso objetivo foi desenvolver e validar um sistema de segmentação semântica para identificar caminhos trafegáveis em ambientes *off-road*. Para isso, dividimos o trabalho em quatro partes:
1. treinar duas arquiteturas, a FCN e o DeepLabv3+, com imagens reais e sintéticas;
2. comparar as duas em precisão e em tempo de inferência;
3. integrar o melhor modelo a um veículo no simulador CARLA;
4. aplicar a segmentação em vídeos reais.

A nossa hipótese era que o DeepLabv3+ teria o melhor resultado, por combinar o contexto da imagem em várias escalas com a recuperação dos detalhes das bordas.

---

## Slide 4 — Segmentação semântica
**Quem fala:** ___ · **Tempo:** ~35 s

Segmentação semântica é a tarefa de classificar cada pixel da imagem. A figura compara três tarefas:
- a classificação dá um único rótulo para a imagem inteira;
- a detecção desenha caixas em volta dos objetos;
- a segmentação diz exatamente quais pixels pertencem a cada classe.

Para dirigir, é isso que interessa: saber a forma exata do caminho. No nosso caso, usamos duas classes, trilha e fundo.

---

## Slide 5 — FCN e DeepLabv3+
**Quem fala:** ___ · **Tempo:** ~55 s

Comparamos duas redes, e as duas usam a ResNet-152, pré-treinada no ImageNet, como codificador.

A FCN é uma rede totalmente convolucional. Ela extrai as características com a ResNet, classifica cada posição e amplia o resultado de uma vez, 32 vezes, até o tamanho da imagem. É simples e rápida. Como não junta informações de camadas intermediárias, perde detalhes nas bordas.

O DeepLabv3+ acrescenta duas peças:
- o ASPP, que aplica convoluções dilatadas em várias taxas para captar contexto em escalas diferentes;
- um decodificador, que traz de volta detalhes das primeiras camadas para refinar as bordas.

Em troca, a rede é um pouco mais pesada: 75 milhões de parâmetros, contra 67,6 milhões da FCN.

---

## Slide 6 — Simulador CARLA
**Quem fala:** ___ · **Tempo:** ~30 s

Para testar a navegação, usamos o CARLA, um simulador de código aberto feito para pesquisa em direção autônoma. Ele oferece câmeras e sensores configuráveis, física de veículos e controle por uma API em Python. Assim conseguimos testar o laço completo, da percepção ao controle, sem riscos e de forma repetível. Usamos a versão 0.9.6, com um mapa *off-road*.

---

## Slide 7 — Do TCC1 ao TCC2
**Quem fala:** ___ · **Tempo:** ~45 s

No fim do TCC1, apresentamos quatro próximos passos:
- **Implementar a FCN:** feito, e ela foi comparada ao DeepLabv3+.
- **Integrar o melhor modelo ao CARLA:** feito, com o DeepLabv3+ dirigindo o veículo.
- **Segmentar vídeos do Baja:** feito, e ampliamos para outros cenários.
- **Treinar com o YAMAHA:** foi a única mudança de plano. As anotações do YAMAHA não seguiam um padrão de cores (a trilha aparecia ora marrom, ora cinza), o que impedia gerar máscaras binárias confiáveis. No lugar dele, entrou o CaSSeD, que também reforçou a parte de imagens reais, já que o Synthetic Offroad é a maior parte dos dados.

---

## Slide 8 — Sugestões da banca do TCC1
**Quem fala:** ___ · **Tempo:** ~50 s

A banca do TCC1 também nos deu sugestões.

Atendemos quatro:
- o número de épocas não é mais fixo em 80, porque passamos a usar parada antecipada;
- medimos o tempo de inferência, tanto no teste quanto em vídeo;
- criamos uma interface para treinar o modelo sem programar;
- fizemos a comparação dos resultados entre FCN e DeepLabv3+.

Outras cinco ficaram fora do escopo deste trabalho: uma terceira classe para obstáculos, os dois focos de precisão na imagem, a luz frontal contra sombras, um *dataset* com imagens do Baja e a comparação com resultados de outros trabalhos. Elas ficam como caminhos para a continuidade do projeto.

---

## Slide 9 — Interface
**Quem fala:** ___ · **Tempo:** ~15 s de fala + vídeo

Uma das sugestões atendidas foi a interface. É uma aplicação web local, que roda no navegador e reúne quatro funções: montar os *datasets*, configurar e acompanhar o treino, comparar métricas e tempos, e segmentar imagens e vídeos. A ideia é que a equipe do Baja consiga treinar e usar os modelos sem precisar programar.

[Reproduzir o vídeo da interface.]

---

## Slide 10 — *Datasets* finais
**Quem fala:** ___ · **Tempo:** ~45 s

Usamos três *datasets*:
- **Freiburg Forest:** imagens reais de trilhas em floresta;
- **Synthetic Offroad:** imagens sintéticas;
- **CaSSeD:** mais imagens reais.

Todas as anotações foram convertidas em máscaras binárias de trilha e fundo, e as imagens foram redimensionadas para 512 por 512 pixels.

No total, foram 5.053 imagens de treino, 891 de validação e 1.669 de teste. No Freiburg e no Synthetic, usamos a divisão oficial dos autores. No CaSSeD, dividimos por trilha, para que o teste tenha apenas trilhas que o modelo nunca viu. A validação é 15% do treino de cada *dataset*, e as duas redes usaram exatamente as mesmas imagens.

---

## Slide 11 — Treinamento
**Quem fala:** ___ · **Tempo:** ~50 s

As duas redes foram treinadas com a mesma configuração:
- otimizador Adam, taxa de aprendizado de 10⁻⁴ e lotes de 5 imagens;
- entropia cruzada com peso 9 para a trilha, para compensar o desequilíbrio entre trilha e fundo;
- parada antecipada pelo mIoU de validação: o treino para quando o mIoU passa 10 épocas sem melhorar.

O treino rodou num computador com processador i9 de 12ª geração e uma placa RTX 3080.

O DeepLabv3+ teve a melhor época na 52ª, com 97,96% de mIoU de validação. A FCN teve a melhor na 23ª, com 95,67%.

Nos gráficos, a *loss* de validação sobe um pouco depois das primeiras épocas, porque o modelo fica mais confiante nas previsões. Como o mIoU continuou melhorando, escolhemos o modelo pelo mIoU.

---

## Slide 12 — Resultados no conjunto de teste
**Quem fala:** ___ · **Tempo:** ~55 s

No conjunto de teste, com 1.669 imagens, o DeepLabv3+ superou a FCN em todas as métricas:
- **mIoU:** 93,89% contra 91,06%;
- **IoU da trilha**, a métrica que mais importa para nós: 89,61% contra 84,86%, uma vantagem de 4,75 pontos percentuais.

Essa vantagem aparece nos três *datasets*. O CaSSeD foi o mais difícil para os dois modelos, o que é esperado: o teste dele tem trilhas reais que não aparecem no treino.

Esse resultado confirma a nossa hipótese de que o DeepLabv3+ segmenta melhor que a FCN.

---

## Slide 13 — Vídeo: treino da equipe Baja
**Quem fala:** ___ · **Tempo:** ~10 s de fala + vídeo

Agora, um vídeo real de um treino da equipe Baja. Essas imagens não fazem parte de nenhum *dataset* de treino.

[Reproduzir o vídeo.]

Os tempos de inferência que vamos mostrar a seguir foram medidos neste vídeo.

---

## Slide 14 — Tempo de inferência
**Quem fala:** ___ · **Tempo:** ~45 s

Para funcionar em tempo real a 30 quadros por segundo, cada quadro precisa ser processado em até 33,3 milissegundos.

No conjunto de teste:
- a FCN levou em média 10,8 ms por imagem;
- o DeepLabv3+ levou 12,9 ms.

No vídeo do Baja, foram 12,2 e 15,5 ms. Os dois modelos ficam abaixo da metade do limite.

No vídeo aparecem alguns picos isolados, mas eles não representam o comportamento típico: a maior parte dos quadros fica perto da média. Ou seja, o DeepLabv3+ é mais preciso e o custo extra é de só cerca de 2 ms por imagem.

---

## Slide 15 — Generalização: cenários nunca vistos
**Quem fala:** ___ · **Tempo:** ~20 s

Também testamos o DeepLabv3+ em cenários que não pertencem a nenhum *dataset* de treino:
- uma gravação nossa, numa área *off-road* aqui da FEI;
- um trecho do jogo DiRT Rally, com um visual bem diferente de tudo o que o modelo viu.

Como não temos máscaras anotadas para esses vídeos, a avaliação é qualitativa.

---

## Slide 16 — Vídeo: área *off-road* da FEI
**Quem fala:** ___ · **Tempo:** ~5 s de fala + vídeo (20 s)

Primeiro, a gravação na área *off-road* da FEI.

[Reproduzir o vídeo.]

---

## Slide 17 — Vídeo: DiRT Rally
**Quem fala:** ___ · **Tempo:** ~10 s de fala + vídeo (28 s)

Agora, o jogo DiRT Rally. O modelo nunca viu imagens desse jogo e mesmo assim continua encontrando a trilha.

[Reproduzir o vídeo.]

Do jogo, vamos para o simulador.

---

## Slide 18 — Navegação no CARLA
**Quem fala:** ___ · **Tempo:** ~55 s

Este é o fluxo da navegação, que se repete 10 vezes por segundo:
1. O CARLA captura o quadro da câmera frontal e o envia para o nosso sistema.
2. O DeepLabv3+ segmenta a imagem, e mantemos só a maior região de trilha.
3. Lemos a trilha em três linhas da imagem, a 5, 7 e 9 metros à frente do veículo.
4. Com elas, o Pure Pursuit calcula o esterço, e o controle de velocidade decide acelerador e freio.
5. Essa ação volta para o CARLA, que move o veículo.

O simulador roda em modo síncrono, então só avança depois de receber a resposta. Nenhum quadro é perdido.

A velocidade fica entre 4 e 8 metros por segundo. Se a trilha some da imagem, o veículo mantém o último esterço e freia depois de um segundo.

---

## Slide 19 — Vídeo: volta no CARLA
**Quem fala:** ___ · **Tempo:** ~10 s de fala + vídeo (44 s)

No vídeo aparecem três painéis:
- à esquerda, o veículo visto de fora;
- à direita, em cima, a trilha detectada sobreposta à imagem da câmera;
- embaixo, a máscara gerada pelo modelo.

[Reproduzir o vídeo.]

---

## Slide 20 — CARLA: resultados
**Quem fala:** ___ · **Tempo:** ~40 s

O veículo completou a volta no mapa, percorrendo 669 dos 674 metros do percurso, sem acionar em nenhum momento o critério de saída de pista. Os números da volta:
- **afastamento lateral médio da linha central:** 0,39 metro;
- **passos com uma roda fora da trilha:** só 0,84%;
- **processamento de cada quadro:** 16,8 ms em média, o equivalente a quase 60 quadros por segundo.

Tudo isso usando apenas a máscara predita pelo modelo, sem nenhuma informação da rota.

---

## Slide 21 — Conclusões e limitações
**Quem fala:** ___ · **Tempo:** ~55 s

Para concluir:
- **Segmentação:** o DeepLabv3+ foi superior em todas as métricas globais, com 89,61% de IoU da trilha contra 84,86% da FCN, e o custo foi pequeno: cerca de 2 milissegundos a mais por imagem.
- **Navegação:** o modelo, sozinho, guiou o veículo por uma volta completa no CARLA, com afastamento médio de 0,39 metro e 16,8 milissegundos por quadro.

O trabalho também tem limitações:
- usamos a ResNet na forma padrão, o que reduz o alcance do módulo ASPP;
- o teste no CARLA foi uma única volta, em um mapa e um clima;
- os vídeos não têm máscaras anotadas, então a avaliação deles é só qualitativa;
- houve picos de latência, e as medições foram feitas numa GPU de mesa, não num hardware embarcado.

---

## Slide 22 — Obrigado
**Quem fala:** ___ · **Tempo:** ~5 s

Muito obrigado pela atenção. Ficamos à disposição para perguntas.

[Opcional: clicar em **▶ Créditos**, no canto inferior direito, para reproduzir o vídeo de créditos (27 s).]

---

## Slide 23 — Apoio: FCN implementada
Mostre este slide apenas se a banca perguntar como a FCN foi implementada. Ele traz a cabeça de classificação, a ampliação direta ×32 e os 67,6 milhões de parâmetros.
