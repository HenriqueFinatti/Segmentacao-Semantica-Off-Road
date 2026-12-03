"""
Créditos de filme: tela preta com nomes subindo de baixo para cima.

Os nomes vêm de um arquivo de texto (por padrão, creditos.txt na mesma pasta
deste script). Formato do arquivo:

    # Texto      -> título (letra grande, negrito)
    ## Texto     -> função (letra pequena, cinza), ex.: ## Direção
    Texto        -> nome
    linha vazia  -> espaço entre blocos (várias linhas = espaço maior)
    // texto     -> comentário (ignorado)

Uso:
    python creditos.py                 -> gera ../videos/creditos.mp4 (1920x1080, 60 fps)
    python creditos.py --tela          -> mostra na tela em vez de gerar vídeo
    python creditos.py --txt outro.txt --saida video.mp4 --resolucao 1280x720 --fps 30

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

# Fonte do vídeo: deixe "" para procurar automaticamente (DejaVu Sans, Liberation, Arial...)
FONTE_TTF = ""
FONTE_TTF_NEGRITO = ""
FONTE_TELA = "Helvetica"  # fonte usada no modo --tela


# ---------------------------------------------------------------------------
# Leitura do .txt e posicionamento das linhas (usado pelos dois modos)
# ---------------------------------------------------------------------------
INVISIVEIS = dict.fromkeys(map(ord, "\u200b\u200c\u200d\u2060\ufeff\u00ad"))


def ler_creditos(caminho: Path):
    if not caminho.exists():
        sys.exit(f"Arquivo não encontrado: {caminho}")

    itens = []
    for bruta in caminho.read_text(encoding="utf-8-sig").splitlines():
        # Remove caracteres invisíveis que vêm de texto copiado (WhatsApp etc.)
        linha = bruta.translate(INVISIVEIS).strip()
        if linha.startswith("//"):
            continue
        if not linha:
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
    return itens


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


def gerar_video(itens, saida: Path, largura, altura, fps):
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

    # Uma faixa alta = [tela preta] + créditos + [tela preta]; cada quadro é
    # uma "janela" dessa faixa, descendo alguns pixels por quadro.
    faixa = Image.new("RGB", (largura, altura * 2 + altura_bloco), "black")
    desenho = ImageDraw.Draw(faixa)
    centro = largura / 2
    for tipo, texto, y in layout:
        _tam, cor, _neg = ESTILOS[tipo]
        desenho.text((centro, altura + y), texto, font=fontes[tipo], fill=cor, anchor="ma")

    # Deslocamento inteiro por quadro deixa a rolagem lisa, sem tremer
    passo = max(1, round(VELOCIDADE * escala / fps))
    percurso = altura + altura_bloco
    quadros_rolagem = math.ceil(percurso / passo) + 1
    quadros_finais = round(SEGUNDOS_PRETO_FINAL * fps)
    total = quadros_rolagem + quadros_finais

    comando = [
        achar_ffmpeg(), "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{largura}x{altura}",
        "-r", str(fps), "-i", "-",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        str(saida),
    ]
    dados = memoryview(faixa.tobytes())
    bytes_linha = largura * 3
    bytes_quadro = bytes_linha * altura

    print(f"Gerando {saida.name}: {largura}x{altura}, {fps} fps, "
          f"{total / fps:.1f} s ({passo * fps} px/s)")
    processo = subprocess.Popen(comando, stdin=subprocess.PIPE)
    try:
        for i in range(total):
            y = min(i * passo, percurso)
            inicio = y * bytes_linha
            processo.stdin.write(dados[inicio:inicio + bytes_quadro])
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
    args = parser.parse_args()

    itens = ler_creditos(args.txt)
    if args.tela:
        mostrar_na_tela(itens)
    else:
        try:
            largura, altura = (int(v) for v in args.resolucao.lower().split("x"))
        except ValueError:
            sys.exit("Resolução inválida. Use o formato LARGURAxALTURA, ex.: 1920x1080")
        gerar_video(itens, args.saida, largura, altura, args.fps)


if __name__ == "__main__":
    main()
