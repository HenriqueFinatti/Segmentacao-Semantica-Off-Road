"""
Créditos de filme: tela preta com nomes subindo de baixo para cima.

Os nomes vêm de um arquivo de texto (por padrão, creditos.txt na mesma pasta
deste script). Formato do arquivo:

    # Texto      -> título (letra grande, negrito)
    ## Texto     -> função (letra pequena, cinza), ex.: ## Direção
    Texto        -> nome
    linha vazia  -> espaço entre blocos (várias linhas = espaço maior)
    > Texto      -> frase final: aparece parada no centro depois que os nomes
                    terminam de subir (várias linhas com > = frase de várias linhas)
    // texto     -> comentário (ignorado)

Imagens (opcional, só no vídeo): liste no arquivo imagens.txt, na ordem em que
devem aparecer, uma por linha:

    caminho/da/imagem.jpg | legenda opcional

Os caminhos são relativos à pasta do imagens.txt. As imagens aparecem uma de
cada vez, com fade, numa lateral da tela, distribuídas por toda a duração dos
créditos; os nomes passam a subir na outra lateral. Sem imagens.txt (ou com ele
vazio), os nomes sobem centralizados como antes.

Música (opcional, só no vídeo): coloque um arquivo chamado musica.mp3 (ou
.m4a, .wav, .ogg, .flac) na pasta deste script. Ela entra com fade e termina
com fade junto com o vídeo. Use --sem-musica para gerar sem som.

Uso:
    python creditos.py                 -> gera ../videos/creditos.mp4 (1920x1080, 60 fps)
    python creditos.py --tela          -> mostra na tela em vez de gerar vídeo
    python creditos.py --txt outro.txt --saida video.mp4 --resolucao 1280x720 --fps 30
    python creditos.py --imagens outra_lista.txt

Requisitos:
    Vídeo: Pillow (pip install pillow) e ffmpeg (sudo apt install ffmpeg)
    Tela:  tkinter (no Linux: sudo apt install python3-tk)

Controles na tela (--tela):
    Esc ou Q -> sair | Espaço -> pausar | Seta ↑ / ↓ -> acelerar / desacelerar
"""

import argparse
import math
import shutil
import subprocess
import sys
import time
from pathlib import Path

PASTA = Path(__file__).resolve().parent

# ---------------------------------------------------------------------------
# CONFIGURAÇÃO
# ---------------------------------------------------------------------------
TXT_PADRAO = PASTA / "creditos.txt"
SAIDA_PADRAO = PASTA.parent / "videos" / "creditos.mp4"  # tcc2/videos

RESOLUCAO = (1920, 1080)  # vídeo
FPS = 60
VELOCIDADE = 130           # pixels por segundo, numa tela de 720 px de altura
SEGUNDOS_PRETO_FINAL = 1.0  # tela preta no fim do vídeo

TELA_CHEIA = True         # só para --tela
REPETIR = False           # só para --tela: recomeça ao terminar

COR_FUNCAO = "#9a9a9a"
COR_NOME = "#ffffff"
MAIUSCULAS_FUNCAO = True  # "## Direção" aparece como DIREÇÃO

# tamanho (px numa tela de 720 px), cor, negrito
ESTILOS = {
    "titulo": (56, COR_NOME, True),
    "funcao": (18, COR_FUNCAO, False),
    "nome": (32, COR_NOME, False),
}
ESPACO_APOS = {"titulo": 14, "funcao": 12, "nome": 14}  # depois de cada linha
ESPACO_LINHA_VAZIA = 56

# Frase final (linhas com > no creditos.txt)
FRASE_SEGUNDOS = 5.0        # tempo parada na tela, sem contar os fades
FADE_FRASE = 1.0            # segundos de fade para entrar e para sair
TAM_FRASE = 34
COR_FRASE = COR_NOME

# Fonte do vídeo: deixe "" para procurar automaticamente (DejaVu Sans, Liberation, Arial...)
FONTE_TTF = ""
FONTE_TTF_NEGRITO = ""
FONTE_TELA = "Helvetica"  # fonte usada no modo --tela

# Imagens durante os créditos
IMAGENS_PADRAO = PASTA / "imagens.txt"
LADO_IMAGENS = "esquerda"   # "esquerda" ou "direita"; os nomes vão para o outro lado
ALTURA_MAX_IMAGEM = 0.62    # fração da altura do vídeo
FADE_IMAGEM = 0.8           # segundos de fade para entrar e para sair
INTERVALO_IMAGENS = 0.4     # segundos de tela vazia entre uma imagem e a próxima
IMAGENS_INICIO = 1.0        # segundos sem imagem no começo da rolagem
IMAGENS_FIM = 2.5           # segundos sem imagem no fim da rolagem
TAM_LEGENDA = 18
COR_LEGENDA = "#bdbdbd"

# Música de fundo (opcional, só no vídeo). Por padrão o script usa o arquivo
# musica.mp3 / .m4a / .wav / .ogg / .flac que estiver na pasta dele.
MUSICA = ""                 # ou um caminho fixo, ex.: "../audio/trilha.mp3"
MUSICA_INICIO = 0.0         # pula os primeiros segundos da música
VOLUME_MUSICA = 1.0         # 0.5 = metade do volume
FADE_MUSICA_ENTRADA = 1.0   # segundos
FADE_MUSICA_SAIDA = 3.0     # segundos, terminando junto com o vídeo


# ---------------------------------------------------------------------------
# Leitura do .txt e posicionamento das linhas (usado pelos dois modos)
# ---------------------------------------------------------------------------
INVISIVEIS = dict.fromkeys(map(ord, "\u200b\u200c\u200d\u2060\ufeff\u00ad"))


def ler_creditos(caminho: Path):
    if not caminho.exists():
        sys.exit(f"Arquivo não encontrado: {caminho}")

    itens, frase = [], []
    for bruta in caminho.read_text(encoding="utf-8-sig").splitlines():
        # Remove caracteres invisíveis que vêm de texto copiado (WhatsApp etc.)
        linha = bruta.translate(INVISIVEIS).strip()
        if linha.startswith("//"):
            continue
        if linha.startswith(">"):
            frase.append(linha[1:].strip())
        elif not linha:
            itens.append(("espaco", ""))
        elif linha.startswith("##"):
            texto = linha[2:].strip()
            itens.append(("funcao", texto.upper() if MAIUSCULAS_FUNCAO else texto))
        elif linha.startswith("#"):
            itens.append(("titulo", linha[1:].strip()))
        else:
            itens.append(("nome", linha))

    # Linhas vazias no começo e no fim não fazem sentido
    while itens and itens[0][0] == "espaco":
        itens.pop(0)
    while itens and itens[-1][0] == "espaco":
        itens.pop()
    if not itens:
        sys.exit(f"O arquivo {caminho} não tem nenhum nome.")
    return itens, frase


def ler_imagens(caminho: Path):
    """Lê o imagens.txt e devolve [(caminho_da_imagem, legenda)]."""
    if not caminho.exists():
        return []
    lista = []
    texto = caminho.read_text(encoding="utf-8-sig").splitlines()
    for numero, bruta in enumerate(texto, start=1):
        linha = bruta.translate(INVISIVEIS).strip()
        if not linha or linha.startswith("//"):
            continue
        arquivo, _, legenda = linha.partition("|")
        imagem = (caminho.parent / arquivo.strip()).resolve()
        if not imagem.is_file():
            sys.exit(f"{caminho.name}, linha {numero}: imagem não encontrada: {imagem}")
        lista.append((imagem, legenda.strip()))
    return lista


def achar_musica(escolhida):
    """Devolve o arquivo de música a usar, ou None para vídeo sem som."""
    if escolhida:
        caminho = Path(escolhida)
        if not caminho.is_absolute():
            caminho = (PASTA / caminho) if escolhida == MUSICA else caminho
        if not caminho.is_file():
            sys.exit(f"Música não encontrada: {caminho}")
        return caminho
    for extensao in (".mp3", ".m4a", ".wav", ".ogg", ".flac", ".aac"):
        caminho = PASTA / f"musica{extensao}"
        if caminho.is_file():
            return caminho
    return None


def montar_layout(itens, escala, altura_linha):
    """Devolve [(tipo, texto, y_do_topo)] e a altura total do bloco de créditos.

    altura_linha(tipo) diz quantos pixels ocupa uma linha daquele tipo."""
    y = 0.0
    layout = []
    for tipo, texto in itens:
        if tipo == "espaco":
            y += ESPACO_LINHA_VAZIA * escala
            continue
        layout.append((tipo, texto, y))
        y += altura_linha(tipo) + ESPACO_APOS[tipo] * escala
    return layout, y


# ---------------------------------------------------------------------------
# Modo vídeo (Pillow + ffmpeg)
# ---------------------------------------------------------------------------
def achar_ffmpeg():
    caminho = shutil.which("ffmpeg")
    if caminho:
        return caminho
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        sys.exit("ffmpeg não encontrado. Instale com:  sudo apt install ffmpeg")


def carregar_fonte(tamanho, negrito):
    from PIL import ImageFont

    escolhida = FONTE_TTF_NEGRITO if negrito else FONTE_TTF
    if negrito:
        candidatas = [escolhida, "DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf",
                      "arialbd.ttf", "Arial Bold.ttf", "/System/Library/Fonts/Helvetica.ttc"]
    else:
        candidatas = [escolhida, "DejaVuSans.ttf", "LiberationSans-Regular.ttf",
                      "arial.ttf", "Arial.ttf", "/System/Library/Fonts/Helvetica.ttc"]
    for nome in candidatas:
        if not nome:
            continue
        try:
            return ImageFont.truetype(nome, tamanho)
        except OSError:
            continue
    print("Aviso: nenhuma fonte TrueType encontrada; usando a fonte padrão do Pillow.")
    return ImageFont.load_default(tamanho)


def quebrar_linhas(texto, fonte, largura_max):
    """Quebra a legenda em linhas que cabem na largura da imagem."""
    linhas, atual = [], ""
    for palavra in texto.split():
        teste = f"{atual} {palavra}".strip()
        if atual and fonte.getlength(teste) > largura_max:
            linhas.append(atual)
            atual = palavra
        else:
            atual = teste
    if atual:
        linhas.append(atual)
    return linhas


def montar_painel(caminho, legenda, largura_max, altura_max, fonte_legenda, escala):
    """Imagem redimensionada + legenda embaixo, sobre fundo preto."""
    from PIL import Image, ImageDraw, ImageOps

    with Image.open(caminho) as original:
        imagem = ImageOps.exif_transpose(original)  # respeita a rotação de fotos de celular
        if imagem.mode in ("RGBA", "LA", "P"):
            imagem = imagem.convert("RGBA")
            fundo = Image.new("RGBA", imagem.size, "black")
            imagem = Image.alpha_composite(fundo, imagem)
        imagem = imagem.convert("RGB")
    imagem = ImageOps.contain(imagem, (largura_max, altura_max), Image.LANCZOS)

    linhas = quebrar_linhas(legenda, fonte_legenda, largura_max) if legenda else []
    subida, descida = fonte_legenda.getmetrics()
    altura_texto = subida + descida
    espaco = round(16 * escala) if linhas else 0
    largura_painel = max([imagem.width] + [math.ceil(fonte_legenda.getlength(l)) for l in linhas])

    painel = Image.new("RGB", (largura_painel, imagem.height + espaco + len(linhas) * altura_texto),
                       "black")
    painel.paste(imagem, ((largura_painel - imagem.width) // 2, 0))
    desenho = ImageDraw.Draw(painel)
    y = imagem.height + espaco
    for linha in linhas:
        desenho.text((largura_painel / 2, y), linha, font=fonte_legenda,
                     fill=COR_LEGENDA, anchor="ma")
        y += altura_texto
    return painel


def suavizar(a):
    """Curva de fade que acelera e desacelera suavemente (0 -> 1)."""
    a = min(1.0, max(0.0, a))
    return a * a * (3 - 2 * a)


def montar_quadro_frase(frase, largura, altura, escala):
    """Tela inteira preta com a frase final centralizada."""
    from PIL import Image, ImageDraw

    fonte = carregar_fonte(round(TAM_FRASE * escala), False)
    linhas = [pedaco for linha in frase
              for pedaco in (quebrar_linhas(linha, fonte, largura * 0.8) or [""])]
    subida, descida = fonte.getmetrics()
    altura_linha = round((subida + descida) * 1.3)
    quadro = Image.new("RGB", (largura, altura), "black")
    desenho = ImageDraw.Draw(quadro)
    y = (altura - altura_linha * len(linhas)) / 2
    for linha in linhas:
        desenho.text((largura / 2, y), linha, font=fonte, fill=COR_FRASE, anchor="ma")
        y += altura_linha
    return quadro


def gerar_video(itens, frase, imagens, musica, saida: Path, largura, altura, fps):
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        sys.exit("Pillow não encontrado. Instale com:  pip install pillow")

    if largura % 2 or altura % 2:
        sys.exit("Largura e altura do vídeo precisam ser números pares.")
    saida.parent.mkdir(parents=True, exist_ok=True)

    escala = altura / 720
    fontes = {tipo: carregar_fonte(round(tam * escala), negrito)
              for tipo, (tam, _cor, negrito) in ESTILOS.items()}

    def altura_linha(tipo):
        subida, descida = fontes[tipo].getmetrics()
        return subida + descida

    layout, altura_bloco = montar_layout(itens, escala, altura_linha)
    altura_bloco = math.ceil(altura_bloco)

    # Divide a tela: uma coluna para os nomes e outra para as imagens
    centro = largura / 2
    paineis = []
    if imagens:
        margem = round(50 * escala)
        mais_larga = max(fontes[tipo].getlength(texto) for tipo, texto, _ in layout)
        coluna_texto = min(largura * 0.6, max(largura * 0.4, mais_larga + 2 * margem))
        if mais_larga + 2 * margem > coluna_texto:
            print("Aviso: há nomes muito longos; eles podem encostar nas imagens.")
        zona = largura - coluna_texto
        if LADO_IMAGENS == "direita":
            centro, centro_imagem = coluna_texto / 2, coluna_texto + zona / 2
        else:
            centro, centro_imagem = zona + coluna_texto / 2, zona / 2

        fonte_legenda = carregar_fonte(round(TAM_LEGENDA * escala), False)
        for caminho, legenda in imagens:
            painel = montar_painel(caminho, legenda, round(zona - 2 * margem),
                                   round(altura * ALTURA_MAX_IMAGEM), fonte_legenda, escala)
            posicao = (round(centro_imagem - painel.width / 2),
                       round((altura - painel.height) / 2))
            paineis.append((painel, Image.new("RGB", painel.size, "black"), posicao))

    # Uma faixa alta = [tela preta] + créditos + [tela preta]; cada quadro é
    # uma "janela" dessa faixa, descendo alguns pixels por quadro.
    faixa = Image.new("RGB", (largura, altura * 2 + altura_bloco), "black")
    desenho = ImageDraw.Draw(faixa)
    for tipo, texto, y in layout:
        _tam, cor, _neg = ESTILOS[tipo]
        desenho.text((centro, altura + y), texto, font=fontes[tipo], fill=cor, anchor="ma")

    # Deslocamento inteiro por quadro deixa a rolagem lisa, sem tremer
    passo = max(1, round(VELOCIDADE * escala / fps))
    percurso = altura + altura_bloco
    quadros_rolagem = math.ceil(percurso / passo) + 1
    quadros_finais = round(SEGUNDOS_PRETO_FINAL * fps)

    # Frase final: entra com fade depois da rolagem, fica parada e sai com fade
    quadros_frase = 0
    if frase:
        quadro_frase = montar_quadro_frase(frase, largura, altura, escala)
        tela_preta = Image.new("RGB", (largura, altura), "black")
        bytes_frase = quadro_frase.tobytes()
        quadros_frase = round((2 * FADE_FRASE + FRASE_SEGUNDOS) * fps)
    total = quadros_rolagem + quadros_frase + quadros_finais

    def quadro_da_frase(i):
        """Bytes do quadro i se ele for da frase final; senão None."""
        j = i - quadros_rolagem
        if not 0 <= j < quadros_frase:
            return None
        t = (j + 1) / fps
        opacidade = suavizar(min(t / FADE_FRASE, (quadros_frase / fps - t + 1 / fps) / FADE_FRASE))
        if opacidade >= 1:
            return bytes_frase
        return Image.blend(tela_preta, quadro_frase, opacidade).tobytes()

    # As imagens dividem igualmente o tempo da rolagem, uma depois da outra
    if paineis:
        inicio_imgs = IMAGENS_INICIO
        fim_imgs = quadros_rolagem / fps - IMAGENS_FIM
        vez = (fim_imgs - inicio_imgs) / len(paineis)
        if vez < 2 * FADE_IMAGEM + 0.5:
            print(f"Aviso: com {len(paineis)} imagens, cada uma fica só {vez:.1f} s na tela. "
                  "Use menos imagens ou diminua VELOCIDADE.")
        fade = max(0.05, min(FADE_IMAGEM, (vez - INTERVALO_IMAGENS) / 2))

    def imagem_no_quadro(t):
        """Devolve (painel, fundo_preto, posição, opacidade) ou None."""
        if not paineis or t < inicio_imgs:
            return None
        k = int((t - inicio_imgs) / vez)
        if k >= len(paineis):
            return None
        t0 = inicio_imgs + k * vez
        t1 = t0 + vez - INTERVALO_IMAGENS
        opacidade = suavizar(min((t - t0) / fade, (t1 - t) / fade))
        return (*paineis[k], opacidade) if opacidade > 0 else None

    duracao = total / fps
    comando = [
        achar_ffmpeg(), "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{largura}x{altura}",
        "-r", str(fps), "-i", "-",
    ]
    if musica:
        # A música entra com fade, sai com fade no fim do vídeo e é cortada
        # na duração dele (se for mais curta, o resto fica em silêncio)
        saida_fade = max(0.0, duracao - FADE_MUSICA_SAIDA)
        filtro = (f"[1:a]asetpts=PTS-STARTPTS,volume={VOLUME_MUSICA},"
                  f"afade=t=in:st=0:d={FADE_MUSICA_ENTRADA},"
                  f"afade=t=out:st={saida_fade:.3f}:d={FADE_MUSICA_SAIDA},apad[musica]")
        comando += [
            "-ss", f"{MUSICA_INICIO}", "-i", str(musica),
            "-filter_complex", filtro, "-map", "0:v", "-map", "[musica]",
            "-c:a", "aac", "-b:a", "192k", "-t", f"{duracao:.3f}",
        ]
    comando += [
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        str(saida),
    ]
    dados = memoryview(faixa.tobytes())
    bytes_linha = largura * 3
    bytes_quadro = bytes_linha * altura

    print(f"Gerando {saida.name}: {largura}x{altura}, {fps} fps, "
          f"{total / fps:.1f} s ({passo * fps} px/s), {len(paineis)} imagem(ns), "
          f"música: {musica.name if musica else 'nenhuma'}")
    processo = subprocess.Popen(comando, stdin=subprocess.PIPE)
    try:
        for i in range(total):
            y = min(i * passo, percurso)
            inicio = y * bytes_linha
            pedaco = dados[inicio:inicio + bytes_quadro]
            extra = imagem_no_quadro(i / fps)
            na_frase = quadro_da_frase(i)
            if na_frase is not None:
                pedaco = na_frase
            elif extra:
                painel, preto, posicao, opacidade = extra
                quadro = Image.frombytes("RGB", (largura, altura), pedaco)
                quadro.paste(Image.blend(preto, painel, opacidade), posicao)
                pedaco = quadro.tobytes()
            processo.stdin.write(pedaco)
            if i % fps == 0 or i == total - 1:
                print(f"\r  {100 * (i + 1) / total:5.1f}%", end="", flush=True)
        processo.stdin.close()
    except BrokenPipeError:
        pass
    if processo.wait() != 0:
        sys.exit("\nO ffmpeg terminou com erro.")
    print(f"\nPronto: {saida}")


# ---------------------------------------------------------------------------
# Modo tela (tkinter)
# ---------------------------------------------------------------------------
def mostrar_na_tela(itens):
    try:
        import tkinter as tk
        from tkinter import font as tkfont
    except ImportError:
        sys.exit("tkinter não encontrado. No Linux:  sudo apt install python3-tk")

    class Previa:
        def __init__(self, raiz):
            self.raiz = raiz
            raiz.title("Créditos")
            raiz.configure(bg="black", cursor="none")
            if TELA_CHEIA:
                raiz.attributes("-fullscreen", True)
            else:
                raiz.geometry("1280x720")

            self.canvas = tk.Canvas(raiz, bg="black", highlightthickness=0)
            self.canvas.pack(fill="both", expand=True)

            self.montado = False
            self.pausado = False
            self.fator_vel = 1.0
            self.centro = self.altura = 0
            self.escala = 1.0
            self.fontes = {}
            self.ultimo = time.perf_counter()

            self.canvas.bind("<Configure>", self.ao_redimensionar)
            for tecla in ("<Escape>", "q", "Q"):
                raiz.bind(tecla, lambda e: raiz.destroy())
            raiz.bind("<space>", lambda e: setattr(self, "pausado", not self.pausado))
            raiz.bind("<Up>", lambda e: self.mudar_velocidade(1.25))
            raiz.bind("<Down>", lambda e: self.mudar_velocidade(1 / 1.25))

        def ao_redimensionar(self, evento):
            if evento.width < 2 or evento.height < 2:
                return
            if not self.montado:
                self.montar(evento.width, evento.height)
                self.montado = True
                self.ultimo = time.perf_counter()
                self.passo()
            else:
                novo_centro = evento.width / 2
                self.canvas.move("all", novo_centro - self.centro, 0)
                self.centro = novo_centro
                self.altura = evento.height

        def montar(self, largura, altura):
            self.centro = largura / 2
            self.altura = altura
            self.escala = e = altura / 720
            self.fontes = {
                tipo: tkfont.Font(family=FONTE_TELA, size=-round(tam * e),
                                  weight="bold" if negrito else "normal")
                for tipo, (tam, _cor, negrito) in ESTILOS.items()
            }
            layout, _ = montar_layout(
                itens, e, lambda tipo: self.fontes[tipo].metrics("linespace"))
            y0 = altura + 20 * e
            for tipo, texto, y in layout:
                self.canvas.create_text(self.centro, y0 + y, text=texto, anchor="n",
                                        font=self.fontes[tipo], fill=ESTILOS[tipo][1])

        def passo(self):
            agora = time.perf_counter()
            dt, self.ultimo = agora - self.ultimo, agora
            if not self.pausado:
                self.canvas.move("all", 0, -VELOCIDADE * self.escala * self.fator_vel * dt)
                _, topo, _, base = self.canvas.bbox("all")
                if base < 0:
                    if REPETIR:
                        self.canvas.move("all", 0, self.altura + 20 * self.escala - topo)
                    else:
                        self.raiz.destroy()
                        return
            self.raiz.after(max(1, round(1000 / FPS)), self.passo)

        def mudar_velocidade(self, fator):
            self.fator_vel = min(8.0, max(0.125, self.fator_vel * fator))

    raiz = tk.Tk()
    Previa(raiz)
    raiz.mainloop()


# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(description="Créditos de filme subindo na tela preta.")
    parser.add_argument("--txt", type=Path, default=TXT_PADRAO,
                        help="arquivo com os créditos (padrão: creditos.txt ao lado do script)")
    parser.add_argument("--saida", type=Path, default=SAIDA_PADRAO,
                        help="arquivo .mp4 de saída (padrão: ../videos/creditos.mp4)")
    parser.add_argument("--resolucao", default=f"{RESOLUCAO[0]}x{RESOLUCAO[1]}",
                        help="resolução do vídeo, ex.: 1920x1080")
    parser.add_argument("--fps", type=int, default=FPS)
    parser.add_argument("--tela", action="store_true",
                        help="mostra a animação na tela em vez de gerar o vídeo")
    parser.add_argument("--imagens", type=Path, default=IMAGENS_PADRAO,
                        help="lista de imagens (padrão: imagens.txt ao lado do script)")
    parser.add_argument("--musica", default=MUSICA,
                        help="arquivo de música (padrão: musica.mp3/.m4a/.wav... ao lado do script)")
    parser.add_argument("--sem-musica", action="store_true", help="gera o vídeo sem som")
    args = parser.parse_args()

    itens, frase = ler_creditos(args.txt)
    imagens = ler_imagens(args.imagens)
    musica = None if args.sem_musica else achar_musica(args.musica)
    if args.tela:
        if imagens or musica or frase:
            print("Aviso: imagens, música e frase final só entram no vídeo, não no modo --tela.")
        mostrar_na_tela(itens)
    else:
        try:
            largura, altura = (int(v) for v in args.resolucao.lower().split("x"))
        except ValueError:
            sys.exit("Resolução inválida. Use o formato LARGURAxALTURA, ex.: 1920x1080")
        gerar_video(itens, frase, imagens, musica, args.saida, largura, altura, args.fps)


if __name__ == "__main__":
    main()
