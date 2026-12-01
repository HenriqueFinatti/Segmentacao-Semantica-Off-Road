# TODO — Revisão do artigo (Artigo/main.tex)

Linhas referentes a `Artigo/main.tex`. Caminhos de código relativos à raiz do repositório.
Números de linha referem-se à versão original do `main.tex` e ficaram defasados com as correções (parágrafos inseridos e removidos); para localizar, busque pelo trecho citado entre aspas.

## Datasets

- [x] **1. Dataset YAMAHA citado, mas não usado** → corrigido (figura do YAMAHA substituída por `imagens/datasets-exemplos.png`).
  - Texto (l. 316–318): Figura 3, `imagens/YamahaDataset.png`, legenda "Imagens da Segmentação Semântica do dataset YAMAHA". → pendente, ver "A fazer na máquina final".
  - [x] Texto (l. 481–482): "a FCN servirá como o baseline [...] nos datasets Freiburg Forest e YAMAHA". → corrigido.
  - Código: `modules/dataset/dataset_service.py` l. 23–27 (`DATASET_NAMES` = Freiburg_Forest, Synthetic_Offroad, CaSSeD); `configs/settings.json` (`Datasets_Labels` sem YAMAHA).

- [x] **2. Objetivo e fluxo da introdução omitem datasets usados e o treino da FCN** → corrigido.
  - Texto (l. 213–214): "treinar o modelo DeepLabv3+ utilizando o dataset Freiburg Forest e integrar dados sintéticos".
  - Texto (l. 223): "pré-processamento das 200 imagens do dataset Freiburg Forest".
  - Código: `configs/settings.json` l. 4–6 (`Freiburg_Forest`, `Synthetic_Offroad`, `CaSSeD` = true); `modules/models/registry.py` l. 6–9 (FCN e DeepLabV3+ treinados).
  - Código: `modules/dataset/converters/freiburg_converter.py` l. 13–52 copia os splits `test` e `train` do Freiburg; em `dataset/train/original` o primeiro índice Freiburg é `Freiburg_Forest_136` (136 imagens antes dele, só no teste).

- [x] **3. Datasets sem referência bibliográfica** → corrigido (entradas `valada2016`, `malek2024`, `dabbiru2025`, citadas na Revisão e na Metodologia).
  - Texto (l. 613): "Freiburg Forest, Synthetic Offroad e CaSSeD" sem citação de origem de nenhum dos três.
  - `Artigo/referencias.bib`: nenhuma entrada para Freiburg Forest, Synthetic Offroad ou CaSSeD.
  - Código: `modules/dataset/downloaders/freiburg_downloader.py` l. 11 (deepscene.cs.uni-freiburg.de); `modules/dataset/downloaders/synthetic_downloader.py` l. 12 (Kaggle `konrmal94/synthetic-offroad-image-dataset`); `configs/paths.py` l. 39–40 (CaSSeD).

- [x] **4. Preparação dos dados não descrita (rótulos, recortes do CaSSeD, divisão treino/validação/teste)** → corrigido (parágrafo novo na Metodologia, após o dos datasets).
  - Texto (l. 612–621): só cita a combinação dos datasets e a máscara binária.
  - Código: `configs/settings.json` l. 19–35 (cores de trilha por dataset: Freiburg `[170,170,170]`, Synthetic `[207,149,30]`, CaSSeD `[155,155,155]` e `[139,87,42]`, tolerância 10).
  - Código: `modules/dataset/cleaners/cassed_cleaner.py` l. 5–14 (descarta `Synthetic_Data`, `Train`, `Test`, `ROSBAGS`; usa só `Real_World_data`).
  - Código: `modules/dataset/converters/cassed_converter.py` l. 35–36, 54 + `settings.json` l. 18 (teste do CaSSeD = trilhas `Main_Trail` e `Powerline`).
  - Código: `modules/dataset/converters/synthetic_converter.py` l. 17–24 (split `val` do Synthetic vai para treino).
  - Código: `modules/training/dataset/split.py` + `settings.json` l. 16–17 (validação = 15% de cada dataset, seed 42).

- [x] **5. Valor da classe trilha na máscara** → corrigido no texto; na Figura 7 continua pendente (item 25).
  - Texto (l. 616): "máscara binária contendo apenas as classes fundo (0) e trilha (255)".
  - Código: `modules/dataset/generators/mask_generator.py` l. 41–42 (máscara gravada com trilha = 1); `modules/models/registry.py` l. 4 (`NUM_CLASSES = 2`, classes 0 e 1). Só a predição salva usa 255 (`modules/segmentation/segmentation_service.py` l. 210).

## Treinamento

- [x] **6. Hiperparâmetros, função de perda e critério de parada não descritos** → corrigido (parágrafo novo na Metodologia, após o de Transfer Learning).
  - Texto (l. 610–690): nenhuma menção a otimizador, learning rate, batch, pesos de classe, função de perda, early stopping/paciência.
  - Código: `modules/training/trainer/trainer.py` l. 50–51 (`CrossEntropyLoss` com `Class_Weights`), l. 93 (Adam); `configs/settings.json` l. 2, 8–12 (EarlyStopping, Patience 5, BATCH_SIZE 4, Image_Size 512, Learning_Rate 1e-4, Class_Weights [1.0, 9.0]).

- [x] **7. Early stopping descrito pela loss e parando na melhor época** → mecanismo corrigido; números de época pendentes (ver "A fazer na máquina final").
  - Texto (l. 698–701): "loss [...] atingindo seu valor mínimo na 16ª época, momento em que o mecanismo de early stopping interrompeu a otimização".
  - Texto (l. 758–760): "mIoU alcançou o pico [...] na 19ª época, momento em que o treinamento foi concluído".
  - Código: `modules/training/earlyStopping/early_stopping.py` l. 12–27 (monitora o mIoU, não a loss; para após `Patience` épocas sem melhora, logo a época final ≠ época do melhor valor); `modules/training/trainer/trainer.py` l. 136, 185–187; `metrics_tracker.py` l. 103–108 (critério = mIoU de validação).

- [x] **8. Comparação direta entre curvas de treino e validação** → texto corrigido (sobreajuste avaliado pelas curvas de loss); conferência pendente (ver "A fazer na máquina final").
  - Texto (l. 704–706): "comportamento equivalente entre os conjuntos de treinamento e validação. A estreita proximidade entre as curvas".
  - Texto (l. 760–763): "estreita aderência entre as curvas de aprendizado dos conjuntos de treinamento e validação".
  - Código: `modules/metrics/metrics_tracker.py` l. 88–89, 136–141 (treino = média do mIoU por batch) vs `trainer.py` l. 140–160 (validação = mIoU da matriz de confusão); nota em `metrics_tracker.py` l. 246–247 e `test_evaluator.py` l. 227–228 ("Os dois não são diretamente comparáveis").

## Arquiteturas

- [x] **9. FCN implementada sem arquitetura de salto nem convoluções transpostas** → corrigido no texto (Revisão, seção da FCN e Resultados); figura da FCN segue no item 23.
  - Texto (l. 297): decodificador "através de camadas de convoluções transpostas"; (l. 298–302) skip connections "vital para o nosso objetivo".
  - Texto (l. 462–469): arquitetura de salto da FCN "vital para o nosso objetivo off-road".
  - Texto (l. 763–765): "o processo de convolucionalização e a arquitetura de salto extraíram características espaciais".
  - Código: `modules/models/fcn.py` l. 11–28 (backbone → classificador → `F.interpolate` bilinear direto; sem fusão de camadas intermediárias); `modules/models/deeplabv3.py` l. 33, 37 (só interpolação bilinear).

- [x] **10. DeepLabv3+ implementado com output stride 32 (backbone sem convolução dilatada)** → corrigido (Metodologia descreve a ResNet padrão, o ASPP a 1/32 e a limitação das taxas 12 e 18).
  - Texto (l. 499–501, 530–531, 533–537): convolução atrous "mantendo a resolução espacial" / "eliminando a necessidade de reduzir drasticamente a resolução" / "mantém a resolução original das camadas internas".
  - Texto (l. 638): mapa "a 1/32 da resolução original (16 × 16 pixels)".
  - Código: `modules/models/deeplabv3.py` l. 10–12 (`resnet152` padrão, sem `replace_stride_with_dilation`), l. 47–58 (dilatações 6/12/18 aplicadas sobre mapa 16×16), l. 33 (ASPP 1/32 → 1/4).

- [x] **11. Mecanismos de atenção atribuídos ao DeepLab** → corrigido.
  - Texto (l. 647–648): "o DeepLab foi projetado para superar essas falhas através de refinamentos espaciais e mecanismos de atenção multi-escala".
  - Código: `modules/models/deeplabv3.py` (nenhum módulo de atenção; ASPP + decodificador).

## Métricas e avaliação

- [x] **12. Definição de acurácia diferente da implementada** → corrigido.
  - Texto (l. 654–655): "A acurácia da segmentação é definida pela razão entre a área corretamente segmentada e a verdade fundamental".
  - Código: `modules/metrics/segmentation_metrics.py` l. 47 (`(tp + tn) / (tp + fp + fn + tn)`, acurácia de pixels sobre a imagem inteira).

- [x] **13. Recall e F1 "para cada classe"; Precisão e IoU por classe não anunciados** → corrigido.
  - Texto (l. 655): "calcularemos o Recall e o F1-score para cada classe".
  - Texto (l. 833): resultados usam também Precisão e IoU da classe Trilha.
  - Código: `modules/metrics/segmentation_metrics.py` l. 3, 40–54 (precisão, recall e F1 só da classe trilha; IoU de trilha e de fundo).

- [x] **14. Valores atribuídos ao gráfico de convergência que ele não mostra** → corrigido (fonte passou a ser os registros de treinamento); conferência pendente (ver "A fazer na máquina final").
  - Texto (l. 698–703): "Evidências do gráfico de convergência indicam que a função de perda [...] a acurácia de validação alcançou o pico de 99,08%".
  - Texto (l. 756–758): "Evidências extraídas do gráfico de convergência [...] a acurácia de validação atingiu o valor máximo de 98,51%".
  - Código: `modules/metrics/chart.py` l. 113–138 (`04_convergence.png` plota loss de treino normalizada, acurácia e mIoU de treino e só o mIoU de validação; sem acurácia nem loss de validação).

- [x] **15. Tempo de inferência de vídeo: "fluxo contínuo" e causa das oscilações** → corrigido (medição descrita na Metodologia); conferência pendente (ver "A fazer na máquina final").
  - Texto (l. 724): "Nos testes executados em fluxo contínuo de vídeo".
  - Texto (l. 732–734): "oscilações no processamento de vídeo decorrentes do carregamento dinâmico de quadros na memória".
  - Código: `processing/video.py` l. 175–203 (quadros extraídos para JPG antes); `modules/segmentation/segmentation_service.py` l. 155–157 (tempo medido só em `predict_tensor`, entre `torch.cuda.synchronize()`, sem carregamento); `modules/metrics/inference_metrics.py` l. 47 ("Tempo apenas do modelo (forward + argmax)").

- [x] **16. Latência do CARLA reaproveitada do teste de vídeo** → texto corrigido; número pendente (ver "A fazer na máquina final").
  - Texto (l. 932–934): "Durante os ensaios dinâmicos, a inferência por quadro sustentou uma latência média de 12,78 ms (aproximadamente 78,3 FPS)".
  - Texto (l. 725): mesmo valor, 12,78 ms, é o do teste em vídeo.
  - Código: `modules/driving/server.py` l. 66–68 (latência medida no CARLA, `inference_ms`); `modules/driving/recorder.py` l. 185 (`summary.json` → `inference_ms`).

- [x] **17. Consistência temporal inter-quadros sem mecanismo correspondente** → corrigido.
  - Texto (l. 813–815): taxas de inferência "garante a preservação da consistência temporal inter-quadros".
  - Texto (l. 936–939): "A preservação da consistência temporal inter-quadros reduziu oscilações bruscas no volante virtual".
  - Código: `modules/driving/server.py` l. 63–120 e `modules/driving/steering.py` l. 69–93 (cada quadro segmentado e convertido em esterço de forma independente; sem filtro temporal; só repete o último esterço quando a trilha some, l. 114–116).

## CARLA

- [x] **18. Nome do mapa** → corrigido no texto (`Offroad_2`); Figura 7 segue no item 25.
  - Texto (l. 668, 895, 930; Figura 7): "Mapa 2 (Mountain 2)" / "Mountain 2".
  - Código: `modules/driving/server.py` l. 33 (`map_name = 'Offroad_2'`); `configs/carla/Offroad_2.csv`; `configs/carla/README.md`.

- [x] **19. Filtragem da máscara descrita como remoção de regiões pequenas** → corrigido no texto; Figura 7 segue no item 25.
  - Texto (l. 672): "filtragem morfométrica (descarte de regiões < 200 px)".
  - Texto (l. 911): máscara exibida "após a filtragem de ruídos isolados < 200 pixels".
  - Código: `modules/driving/steering.py` l. 37–48 (mantém só a maior região conectada; descarta-a se < 200 px).
  - Código: `modules/driving/recorder.py` l. 37, 99–102 (o painel da máscara é a saída do modelo "antes de qualquer filtro").

- [x] **20. Referência das distâncias e do deslocamento lateral no Pure Pursuit** → corrigido no texto; Figura 7 segue no item 25.
  - Texto (l. 672–673): "linhas de referência [...] correspondentes a distâncias de 5 m, 7 m e 9 m à frente".
  - Texto (l. 912–915): "três linhas de referência (5 m, 7 m e 9 m à frente do veículo), determinou-se o deslocamento lateral y em relação ao centro da pista".
  - Código: `modules/driving/steering.py` l. 13–22 (distâncias a partir da câmera, que fica 2 m à frente do centro do carro), l. 88 (`x = distance + CAMERA_FORWARD`), l. 57–60 (y = deslocamento do centro da trilha em relação ao eixo da câmera), l. 93 (esterço = média das três linhas).
  - Código: `modules/driving/steering.py` l. 9–11, 33–34 (quadro recortado nas linhas 92–508 antes da inferência; não citado no texto).

- [x] **21. Faixa de velocidade e frenagem em curvas** → corrigido no texto (4–8 m/s, configuração do README); Figura 7 segue no item 25.
  - Texto (l. 674–675): "velocidade é regulada entre 1,0 e 2,0 m/s com frenagem automática em curvas acentuadas".
  - Texto (l. 917): "mantendo a velocidade entre 1,0 e 2,0 m/s".
  - Código: `modules/driving/controller.py` l. 9–12, 37–38 (frenagem em curva só acima de 5,0 m/s, inalcançável com máximo 2,0 m/s).
  - `README.md` l. 40: execução documentada com `--min-speed 4 --max-speed 8`.
  - Figura `implementacao-seg-tempo-real.png`: overlay mostra "7.4 m/s".

## Figuras

- [x] **22. Figura 1 mostra segmentação multiclasse** → substituída por `imagens/introducao-segmentacao-binaria.png` (Freiburg_Forest_207, DeepLabv3+ "Final 2").
  - Arquivo: `Artigo/imagens/Imagem-introducao.png` — saída com 6 classes (Trilha, Vegetação densa, Vegetação baixa, Tronco, Rocha, Céu).
  - Texto (l. 612): "segmentação semântica binária"; código: `modules/models/registry.py` l. 4 (`NUM_CLASSES = 2`).

- [x] **23. Figura 5 (FCN) não corresponde à FCN implementada** → substituída por diagrama próprio (`imagens/fcn-implementada.png`).
  - Arquivo: `Artigo/imagens/FCN.png` — rede tipo VGG (32–512 canais, "Conv + Tanh + Mvn", MaxPooling) com fusões Pred1–Pred4.
  - Código: `modules/models/fcn.py` (ResNet-152 + Conv 3×3/1×1 + interpolação bilinear direta, sem fusões).
  - `referencias.bib` l. 228–237: fonte da figura é um artigo de ressonância cardíaca.

- [x] **24. Figura 6 (DeepLabv3+) com "Upsample by 4" após o ASPP** → substituída por diagrama próprio (`imagens/deeplab-implementado.png`).
  - Arquivo: `Artigo/imagens/DeepLab.png` — saída do ASPP com "Upsample by 4" antes do Concat.
  - Código: `modules/models/deeplabv3.py` l. 33 (ASPP em 1/32 interpolado para 1/4, fator 8).

- [x] **25. Figura 7 (fluxograma) com as mesmas divergências do texto** → redesenhada (`imagens/metodologia-fluxograma.png`).
  - Arquivo: `Artigo/imagens/Metodologia_fluxograma.png` — "trilha = 255" (ver item 5); "Recall e F1-score por classe" (item 13); "Mountain 2" (item 18); "Filtro < 200 px" (item 19); "Centro a 5, 7 e 9 m" (item 20); "v: 1,0–2,0 m/s" (item 21).

- [x] **26. Figura do CARLA: painel esquerdo não é a câmera frontal** → legenda e texto corrigidos (painéis descritos por posição).
  - Texto (l. 926): legenda "(a) Imagem RGB da câmera frontal, (b) Sobreposição semântica e (c) Máscara binária".
  - Texto (l. 909–910): "a cena RGB original capturada pelo simulador".
  - Arquivo: `Artigo/imagens/implementacao-seg-tempo-real.png` — painel esquerdo rotulado "CARLA" (visão de trás do carro); painéis sem marcação (a), (b), (c); rótulo "Mascara do modelo" sem acento.
  - Código: `carla_client/env.py` l. 79–89 e `modules/driving/recorder.py` l. 38, 105–112 (painel "CARLA" = câmera de acompanhamento atrás e acima do carro, não usada pelo modelo).

- [x] **27. Figuras de resultados apontam para caminhos inexistentes / não versionados** → caminhos trocados para `Artigo/imagens/resultados/`; arquivos pendentes (ver "A fazer na máquina final").
  - Texto (l. 716, 742, 749, 773, 797, 804, 840, 863, 870): `../results/deeplabv3+/images/...`, `../results/fcn/images/...`, `../results/comparacao/...`.
  - Repositório: `results/` contém só `configuracoes/`, `registro.json`, `logs_sistema.txt`; `.gitignore` (seção Interface) ignora `results/`.
  - `results/configuracoes/<id>/images/`: só 01–05, 07, 08 (sem `09_tempo_inferencia_*`).

- [x] **28. Figuras sem referência no texto e referências fixas/incompletas** → labels renomeados, números fixos trocados por `\ref` e figuras citadas no texto (exceto YAMAHA, que será removida).
  - Figuras 3, 4, 5, 6 e 8–16 não são citadas no texto.
  - Texto (l. 218, 263): "Figura 1", "Figura 2" escritos à mão (sem `\ref`).
  - Texto (l. 666): "na imagem 7" (sem `\ref`, "imagem" em vez de "Figura").
  - [x] Texto (l. 908): "Conforme apresentado na Figura, a exibição" — número ausente (PDF p. 12). → corrigido no item 26.
  - Labels com extensão de arquivo e espaço: l. 246 `fig:introducao-image.png`, l. 494 `fig:FCN example.png`, l. 806 `fcn-metrics3.png` (sem prefixo `fig:`).

## Referências

- [x] **29. Chave de citação inexistente** → corrigido.
  - Texto (l. 618, 631, 633): `\cite{..., BEYCIMEN2016113680}`.
  - `referencias.bib` l. 115: chave existente é `BEYCIMEN2026113680`. PDF (p. 7–8) imprime "BEYCIMEN2016113680".

- [x] **30. Entradas duplicadas / dados incorretos na bibliografia** → corrigido (Long e Garcia-Garcia unificados; páginas de Han2021; Maturana2017 sem alteração).
  - `referencias.bib` l. 220 (`Long2015`) e l. 270 (`Long_2015_CVPR`): mesmo artigo; texto usa as duas (l. 650 usa `Long_2015_CVPR`).
  - `referencias.bib` l. 63–68: chave `Maturana2017` com `year = {2018}`.
  - `referencias.bib` l. 278–286 (`Han2021`): páginas `136071--136081` (publicação: 136071–136082).

- [x] **31. Artigos originais do DeepLabv3+ e do CARLA não citados** → corrigido (`chen2018deeplabv3plus`, `dosovitskiy2017carla`).
  - `referencias.bib`: sem entrada para DeepLabv3+ (Chen et al.) nem para o CARLA (Dosovitskiy et al.).
  - Texto (l. 498–565, 568–608): DeepLabv3+ e CARLA descritos citando apenas surveys.

## Estrutura e cabeçalho

- [x] **32. Cabeçalho e identificação** → corrigido ("2º semestre/2026" e "Prof. Dr.").
  - Texto (l. 104): "1º semestre/2025".
  - Texto (l. 135): "Orientador: Pr. Dr. Isaac Jesus da Silva".

- [x] **33. Organização do artigo descrita como capítulos com numeração arábica** → corrigido (seções com `\label` e `\ref`).
  - Texto (l. 233–240): "O Capítulo 2 [...] O Capítulo 3 [...] No Capítulo 4"; seções do documento são I–IV romanas (l. 56) e a seção IV também cobre a integração no CARLA (l. 889).

- [x] **34. Tempo verbal de projeto em trabalho concluído** → corrigido (resumo reescrito; hipóteses da introdução mantidas no futuro).
  - Texto (l. 146–151): "O modelo será treinado", "Pretendemos aplicar", "escolheremos o modelo".
  - Texto (l. 226, 286, 344, 387, 423, 485, 514, 517, 649, 653, 655, 688): "será executada", "Utilizaremos", "Analisaremos", "calcularemos", "Monitoraremos".
  - Código: modelos treinados e integrados (`results/configuracoes/`, `modules/driving/`).

- [x] **36. Artigo sem seção de Conclusão** → seção V criada (resultados, CARLA e limitações; sem trabalhos futuros, por decisão do grupo) e citada no parágrafo de organização.
  - `main.tex`: seções I–IV (Introdução, Revisão Bibliográfica, Metodologia, Resultados) seguidas direto de "Referências".
  - Incluir achados principais, limitações (ex.: taxas 12 e 18 do ASPP a 1/32, item 10) e trabalhos futuros; ao criar, citar a nova seção no parágrafo de organização (item 33).

## Gramática e tipografia (item único)

- [x] **35. Erros gramaticais, ortográficos e tipográficos** → corrigido.
  - [x] l. 143: "devido a dificuldade" (crase). → corrigido no item 34.
  - [x] l. 146: "com as arquitetura DeepLabV3+". → corrigido no item 34.
  - l. 215, 392, 428, 556: "linkando" (anglicismo).
  - l. 240: "DeepLab\cite{...}" (corrigido no item 33) e l. 608: "estruturados\cite{...}" (sem espaço antes da citação).
  - l. 334: "transferênca".
  - l. 571: "Atualmente, o é amplamente utilizado" (palavra faltando).
  - l. 636: "IMAGENET1K\\\_V1" (`\\` gera quebra de linha).
  - l. 643: "distintas. \cite{...}." (ponto antes e depois da citação).
  - [x] l. 672: "filtragem morfométrica" → corrigido no item 19.
  - l. 730–731: "estabelecidos abaixo de latência < 33,3 ms" (redundante).
  - l. 789: "taxa de processamento bem acima do patamar mínimo de latência < 33,3 ms" (taxa vs. latência).
  - l. 841: "Comparação da métricas".
  - l. 850: "$11,25\text{ ms}$frente" (sem espaço).
  - l. 855: "de latência < 33,3 ms)" (parêntese sem abertura).
  - l. 856: "às amostragem paralelas".
  - l. 922: "curvas acentuadas e aclives acentuados" (repetição).
  - l. 946: "no computador, cujo as especificações"; "Intel-Core I9 de 12° geração" (ordinal com símbolo de grau).
  - l. 948 (comentário): "disponobilizado".
  - Aspas retas `"..."` em LaTeX (l. 230, 263, 308, 351, 362, 378, 455, 500, 535, 690): produzem aspas de fechamento nas duas pontas.

## A fazer na máquina final

- [x] **Figura de exemplos dos datasets (substitui a Figura 3 — YAMAHA, item 1)** → feita (Freiburg_Forest_37, Synthetic_Offroad_47, CaSSeD_706).
  - Usar imagens originais dos datasets e as máscaras binárias geradas pelo pipeline (`dataset/train/original`, `dataset/train/mask` ou `dataset/test/...`).
  - Incluir os três datasets usados: Freiburg Forest, Synthetic Offroad e CaSSeD (no ambiente de desenvolvimento não há imagens do CaSSeD).
  - Máscaras em `dataset/*/mask` são gravadas com trilha = 1 (ficam pretas se abertas direto); converter para 0/255 ao montar a figura.
  - Posicionar na Metodologia e remover `imagens/YamahaDataset.png` (l. 314–319).

- [x] **Conferir épocas, tempos e métricas de validação (itens 7 e 14)** → atualizado com os `stats.md` finais (DeepLabv3+: época 52, 3 h 53 min 40 s, acurácia val. 99,35%, mIoU val. 97,96%; FCN: época 23, 1 h 45 min 42 s, 98,58%, 95,67%) e tempos no teste (12,9/13,7 ms e 10,8/11,4 ms).
  - Texto (Resultados, DeepLabv3+): melhor época 16ª e tempo total 57 min 13 s.
  - Texto (Resultados, FCN): melhor época 19ª e tempo total 1 h 10 min 29 s.
  - Conferir em `results/configuracoes/<id>/statistics/stats.md` ("Total de Épocas", mensagem da melhor época, "Tempo Total"): melhor época = maior mIoU de validação; época final = melhor + 10 (paciência 10 no treino final).
  - Texto (Resultados): acurácia de validação 99,08% / 98,51% e mIoU de validação 97,16% / 95,48% (DeepLabv3+ / FCN). Conferir no `stats.md` que são valores de validação (linhas "Acurácia Val." e "mIoU Val."), não de treino.

- [x] **Conferir "sem divergência" nas curvas de loss (item 8)** → não se confirmou (loss de validação sobe a partir da época ~14 no DeepLabv3+ e ~12 na FCN); texto reescrito e figuras trocadas por `01_loss.png`.
  - Texto (Resultados, DeepLabv3+ e FCN): "a loss de validação acompanhou a de treinamento [...] sem divergência".
  - Conferir em `results/configuracoes/<id>/images/01_loss.png` de cada modelo; Henrique enviará os gráficos atualizados ao final dos ajustes.
  - Decidir se `01_loss.png` substitui ou acompanha `04_convergence.png` no artigo (o gráfico de convergência não mostra a loss de validação; ver também item 14).

- [x] **Conferir "oscilações pontuais" nos tempos de vídeo (item 15)** → confirmado (picos de até 259,7 ms no DeepLabv3+ e 176,2 ms na FCN).
  - Texto (Resultados, DeepLabv3+): "As distribuições de tempo revelam baixa variância [...] com oscilações pontuais nos quadros do vídeo."
  - Conferir em `09_tempo_inferencia_*` (vídeo) de cada modelo; se não houver oscilação, remover a frase.

- [x] **Preencher a latência do CARLA (item 16)** → 16,8 ms (59,5 FPS), do `summary.json` final; figura do CARLA trocada por `imagens/carla-execucao.png`.
  - Texto (Resultados, CARLA): marcadores vermelhos `\textcolor{red}{XX,XX}` ms e `\textcolor{red}{XX}` FPS.
  - Preencher com a média de `inference_ms` do `summary.json` da execução usada como resultado (`results/carla/<execução>/summary.json`); FPS = 1000 / média.

- [x] **Nova Figura 1: exemplo binário do DeepLabv3+ (item 22)** → feita.
  - Substitui `imagens/Imagem-introducao.png` (6 classes).
  - Separar: 1 imagem RGB de entrada (do conjunto de teste, de preferência real: Freiburg Forest ou CaSSeD), a máscara predita pelo DeepLabv3+ final para essa imagem e a sobreposição baixada pela interface (trilha em vermelho).
  - Usar uma imagem diferente das escolhidas para a figura dos datasets (item 1).
  - Ajustar a legenda ("Fluxo principal da segmentação semântica com DeepLabv3+") ao conteúdo novo.

- [x] **(Opcional) Rótulo sem acento na figura do CARLA (item 26)** → rótulo trocado para "Resultado do modelo" no `recorder.py`; a figura atual (`imagens/carla-execucao.png`) ainda mostra o rótulo antigo até uma nova gravação.
  - `modules/driving/recorder.py` (`build_comparison`): rótulo "Mascara do modelo" sai sem acento (OpenCV não desenha acentos).
  - Antes de gravar a execução final, trocar por um rótulo sem acentos (ex.: "Resultado do modelo") e substituir `imagens/implementacao-seg-tempo-real.png` por um quadro da nova execução.

- [x] **Copiar os gráficos de resultados para o artigo (item 27)**
  - [x] `01_loss.png` de cada modelo copiado e usado no lugar de `04_convergence.png` (item 8).
  - [x] `comparacao/tempo_inferencia_media.png` e `comparacao/tempo_inferencia_por_imagem.png` (interface, teste).
  - [x] `deeplabv3+/tempo_inferencia_video.png` (GOPR1250).
  - [x] `fcn/tempo_inferencia_video.png` (GOPR1250).
  - [x] `comparacao/avaliacao_teste.png` não enviado → figura substituída pela Tabela `tab:metricas-teste` (dados dos `avaliacao_teste.md`).

- [x] **Configuração do treino final diferente do texto** → corrigido (batch 5 e paciência 10 na Metodologia, nos Resultados e no fluxograma; conforme `stats.md` do DeepLabv3+ e da FCN).

- [x] **Números ainda antigos, marcados em vermelho no PDF**
  - [x] Métricas de teste (Comparação dos Resultados) e parágrafo de escolha do modelo (ainda tinha $5,2$ / $88,6\%$ / $83,4\%$ / $93,3\%$, sem vermelho).
  - [x] Tempos do DeepLabv3+ no vídeo GOPR1250.
  - [x] Tempos da FCN no vídeo GOPR1250 (12,2 ms; mediana 12,3; P95 12,6; máx. 38,9; 82,1 FPS).
- [x] **Figuras de tempo de inferência** → só as enviadas: tempo por imagem no teste (figura única para os dois modelos), tempo médio no teste (comparação) e um gráfico de vídeo por modelo; figuras por modelo do teste e comparação em vídeo removidas.

- [x] **Métricas do CARLA no texto** → parágrafo com volta completa, afastamento lateral, roda fora da borda, linhas encontradas e erro de esterço (`summary.json`).

- [x] **Vírgula decimal com espaço no modo matemático** → `\usepackage{icomma}` no preâmbulo.
