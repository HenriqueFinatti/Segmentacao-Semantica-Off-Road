import os
import cv2
import numpy as np

from configs import paths
from modules.models.registry import MODELS

# Mesma cor e transparência do overlay do CARLA (vermelho em BGR)
TRAIL_COLOR = np.array([0, 0, 255], dtype=np.uint8)
TRAIL_ALPHA = 0.45

# Quadros extraídos em JPG: gravar é ~10x mais rápido que PNG e ocupa bem menos disco.
# A perda da qualidade 95 é irrelevante, porque o vídeo de origem já vem comprimido.
# As máscaras continuam em PNG: JPG criaria valores intermediários nas bordas.
FRAME_EXTENSION = '.jpg'
FRAME_JPEG_QUALITY = 95
FRAME_WRITE_PARAMS = [cv2.IMWRITE_JPEG_QUALITY, FRAME_JPEG_QUALITY]

class Video:

    def __init__(self, video_path=paths.VIDEO_PATH, output_dir=paths.VIDEO_OUTPUT_DIR,
                 frames_dir=paths.VIDEO_FRAMES_DIR, segmented_frames_dir=paths.VIDEO_SEGMENTED_FRAMES_DIR):
        self.video_path = video_path
        self.output_dir = output_dir
        self.images_dir = frames_dir
        self.segmented_images_dir = segmented_frames_dir

        os.makedirs(self.output_dir, exist_ok=True)

        self.video_fps = None

    def clear_frames(self):
        # Remove frames de um vídeo anterior, senão um vídeo mais curto herdaria os frames finais do outro
        for folder in [self.images_dir, self.segmented_images_dir]:
            if os.path.isdir(folder):
                paths.safe_rmtree(folder)
            os.makedirs(folder, exist_ok=True)

    def extract_video(self):
        frame_count = 0
        video = cv2.VideoCapture(self.video_path)

        if not video.isOpened():
            raise FileNotFoundError(f"Não foi possível encontrar o video no caminho especificado: {paths.relative(self.video_path)}")

        self.clear_frames()

        self.video_fps = video.get(cv2.CAP_PROP_FPS)
        total_frames = int(video.get(cv2.CAP_PROP_FRAME_COUNT))

        if self.video_fps <= 0:
            video.release()
            raise ValueError("Não foi possível obter um FPS válido do vídeo.")

        try:
            frame_id = 0
            while video.isOpened():
                success, frame = video.read()
                
                # Se falhou, geralmente indica que o vídeo chegou ao fim de forma natural
                if not success:
                    break 

                frame_path = os.path.join(self.images_dir, f"frame_{frame_id:06d}{FRAME_EXTENSION}")
                cv2.imwrite(str(frame_path), frame, FRAME_WRITE_PARAMS)

                frame_count += 1
                frame_id += 1
        finally:
            video.release()

        return frame_count

    def _draw_inference_time(self, frame, model, inference_ms):
        # Fontes do OpenCV não suportam acentos
        text = f"{model.upper()} | Inferencia: {inference_ms:.1f} ms ({1000 / inference_ms:.1f} FPS)"
        position = (10, 25)
        font = cv2.FONT_HERSHEY_SIMPLEX

        cv2.putText(frame, text, position, font, 0.6, (0, 0, 0), 4, cv2.LINE_AA)
        cv2.putText(frame, text, position, font, 0.6, (0, 255, 255), 1, cv2.LINE_AA)

    def _overlay_mask(self, frame, mask):
        # Pinta a trilha prevista sobre uma cópia do frame original, como no overlay do CARLA
        return paint_trail(frame.copy(), mask)

    def _open_writer(self, output_path, size):
        writer = cv2.VideoWriter(output_path, cv2.VideoWriter_fourcc(*"mp4v"), self.video_fps, size)

        if not writer.isOpened():
            raise RuntimeError(f"Não foi possível criar o vídeo: {paths.relative(output_path)}")

        return writer

    def _frame_path(self, mask_filename):
        # A máscara é sempre PNG; o quadro original é JPG (ou PNG, se extraído por uma versão antiga)
        stem = os.path.splitext(mask_filename)[0]
        frame_path = os.path.join(self.images_dir, stem + FRAME_EXTENSION)
        return frame_path if os.path.exists(frame_path) else os.path.join(self.images_dir, stem + '.png')

    def _build_video(self, model, inference_times=None):
        masks_path = os.path.join(self.segmented_images_dir, model)
        frames = sorted(
            filename for filename in os.listdir(masks_path) if filename.endswith(".png")
        )

        if not frames:
            raise FileNotFoundError(f"Nenhuma imagem encontrada em {paths.relative(masks_path)}")

        first_frame = cv2.imread(self._frame_path(frames[0]))

        if first_frame is None:
            raise RuntimeError(f"Não foi possível ler o frame original {frames[0]} em {paths.relative(self.images_dir)}")

        height, width = first_frame.shape[:2]
        overlay_writer = self._open_writer(os.path.join(self.output_dir, f"{model}.mp4"), (width, height))
        mask_writer = self._open_writer(os.path.join(self.output_dir, f"{model}_mascara.mp4"), (width, height))

        try:
            for filename in frames:
                frame_path = self._frame_path(filename)
                mask_path = os.path.join(masks_path, filename)
                frame = cv2.imread(frame_path)
                mask = cv2.imread(mask_path, cv2.IMREAD_GRAYSCALE)

                if frame is None or mask is None:
                    raise RuntimeError(f"Não foi possível ler o frame ou a máscara de {filename}")

                # As máscaras já vêm no tamanho do frame; isto só protege contra máscaras antigas em 512x512
                if mask.shape != (height, width):
                    mask = cv2.resize(mask, (width, height), interpolation=cv2.INTER_NEAREST)

                overlay = self._overlay_mask(frame, mask)
                mask_frame = cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR)

                frame_name = os.path.splitext(filename)[0]
                if inference_times and frame_name in inference_times:
                    self._draw_inference_time(overlay, model, inference_times[frame_name])
                    self._draw_inference_time(mask_frame, model, inference_times[frame_name])

                overlay_writer.write(overlay)
                mask_writer.write(mask_frame)
        finally:
            overlay_writer.release()
            mask_writer.release()


    def make_segmented_video(self, segmentation_results=None):
        segmentation_results = segmentation_results or {}

        for model in MODELS:
            if not os.path.isdir(os.path.join(self.segmented_images_dir, model)):
                print(f"Pulando vídeo do {model.upper()}: nenhuma imagem segmentada.")
                continue

            inference_times = segmentation_results.get(model, {}).get('inference_times')
            self._build_video(model, inference_times)


def read_video_info(video_path):
    """Retorna (fps, total de quadros) ou None se o arquivo não for um vídeo que o OpenCV consegue abrir."""
    video = cv2.VideoCapture(video_path)
    try:
        if not video.isOpened():
            return None
        fps = video.get(cv2.CAP_PROP_FPS)
        success, _ = video.read()
        if not success or fps <= 0:
            return None
        return fps, int(video.get(cv2.CAP_PROP_FRAME_COUNT))
    finally:
        video.release()


def extract_frames(video_path, output_dir, prefix, on_frame=None):
    """Salva cada quadro do vídeo como <prefix>_quadro_000000.jpg em output_dir. Retorna a lista de nomes e o FPS."""
    video = cv2.VideoCapture(video_path)

    if not video.isOpened():
        raise FileNotFoundError(f"Não foi possível abrir o vídeo: {paths.relative(video_path)}")

    fps = video.get(cv2.CAP_PROP_FPS)
    total = int(video.get(cv2.CAP_PROP_FRAME_COUNT))
    os.makedirs(output_dir, exist_ok=True)
    names = []

    try:
        while True:
            success, frame = video.read()
            if not success:
                break

            name = f"{prefix}_quadro_{len(names):06d}{FRAME_EXTENSION}"
            if not cv2.imwrite(os.path.join(output_dir, name), frame, FRAME_WRITE_PARAMS):
                raise RuntimeError(f"Não foi possível gravar o quadro {name}")
            names.append(name)

            if on_frame:
                on_frame(len(names), max(total, len(names)))
    finally:
        video.release()

    return names, fps


def paint_trail(frame, mask):
    """Pinta a trilha prevista (pixels > 0 da máscara) sobre a imagem BGR, na mesma cor do overlay do CARLA."""
    height, width = frame.shape[:2]
    if mask.shape != (height, width):
        mask = cv2.resize(mask, (width, height), interpolation=cv2.INTER_NEAREST)
    if mask.dtype != np.uint8:
        mask = (mask > 0).astype(np.uint8)

    # Mistura o quadro inteiro com a cor da trilha e copia só os pixels de trilha (máscara != 0).
    # ~10x mais rápido que indexar com a máscara booleana em numpy; difere no máximo 1 nível de cor (arredondamento)
    tint = np.empty_like(frame)
    tint[:] = TRAIL_COLOR
    blended = cv2.addWeighted(frame, 1 - TRAIL_ALPHA, tint, TRAIL_ALPHA, 0)
    cv2.copyTo(blended, mask, frame)
    return frame


def build_overlay_image(image_path, mask_path):
    """PNG (bytes) da imagem com a trilha prevista pintada por cima, para baixar."""
    frame = cv2.imread(image_path)
    mask = cv2.imread(mask_path, cv2.IMREAD_GRAYSCALE)
    if frame is None or mask is None:
        raise RuntimeError(f"Não foi possível ler a imagem ou a máscara de {os.path.basename(image_path)}")

    ok, png = cv2.imencode('.png', paint_trail(frame, mask))
    if not ok:
        raise RuntimeError(f"Não foi possível gerar a sobreposição de {os.path.basename(image_path)}")
    return png.tobytes()


def even(value):
    # Codificadores de vídeo exigem largura e altura pares
    return max(2, int(round(value / 2)) * 2)


def draw_text(image, text, position, scale):
    # Fontes do OpenCV não suportam acentos
    thickness = max(1, round(2 * scale))
    cv2.putText(image, text, position, cv2.FONT_HERSHEY_SIMPLEX, scale, (0, 0, 0), thickness + 3, cv2.LINE_AA)
    cv2.putText(image, text, position, cv2.FONT_HERSHEY_SIMPLEX, scale, (255, 255, 255), thickness, cv2.LINE_AA)


def build_three_view_frame(frame, mask, label=None):
    """Quadro no formato do vídeo de comparação do CARLA: a imagem original grande à esquerda e, à direita,
    a sobreposição (em cima) e a máscara do modelo (embaixo), cada uma com metade da altura. Os painéis não
    têm rótulo; só o nome da configuração (label) fica no canto da original.
    Sem máscara (quadro que falhou), a sobreposição fica sem pintura e o painel da máscara fica preto."""
    height, width = frame.shape[:2]
    panel_size = (even(width / 2), even(height / 2))
    # A original ocupa a altura dos dois painéis empilhados, mantendo a proporção
    left_size = (even(width * 2 * panel_size[1] / height), 2 * panel_size[1])

    if mask is not None and mask.shape != (height, width):
        mask = cv2.resize(mask, (width, height), interpolation=cv2.INTER_NEAREST)

    overlay = paint_trail(frame.copy(), mask) if mask is not None else frame.copy()
    mask_image = cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR) if mask is not None else np.zeros_like(frame)

    original = cv2.resize(frame, left_size, interpolation=cv2.INTER_AREA) if left_size != (width, height) else frame.copy()
    overlay = cv2.resize(overlay, panel_size, interpolation=cv2.INTER_AREA)
    mask_image = cv2.resize(mask_image, panel_size, interpolation=cv2.INTER_AREA)

    if label:
        scale = max(0.5, original.shape[0] / 1040)
        draw_text(original, label, (int(10 * scale), int(30 * scale)), scale)

    return np.hstack([original, np.vstack([overlay, mask_image])])


def build_segmented_video(frames_dir, masks_dir, frame_names, output_path, fps, label=None, on_frame=None):
    """Monta o MP4 para baixar com as três visualizações de cada quadro (original, sobreposição e máscara),
    no mesmo formato do vídeo de comparação do CARLA."""
    if not frame_names:
        raise ValueError("Nenhum quadro para montar o vídeo.")

    writer = None
    try:
        for index, name in enumerate(frame_names):
            frame = cv2.imread(os.path.join(frames_dir, name))
            if frame is None:
                raise RuntimeError(f"Não foi possível ler o quadro {name}")
            mask_path = os.path.join(masks_dir, os.path.splitext(name)[0] + '.png')
            mask = cv2.imread(mask_path, cv2.IMREAD_GRAYSCALE) if os.path.exists(mask_path) else None

            combined = build_three_view_frame(frame, mask, label)

            if writer is None:
                # O tamanho do vídeo vem do primeiro quadro montado
                writer = cv2.VideoWriter(output_path, cv2.VideoWriter_fourcc(*"mp4v"), fps,
                                         (combined.shape[1], combined.shape[0]))
                if not writer.isOpened():
                    raise RuntimeError(f"Não foi possível criar o vídeo: {paths.relative(output_path)}")

            writer.write(combined)
            if on_frame:
                on_frame(index + 1, len(frame_names))
    finally:
        if writer is not None:
            writer.release()
