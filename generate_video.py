import math
import random
import tempfile
from pathlib import Path

import arabic_reshaper
from bidi.algorithm import get_display
from google.cloud import texttospeech
from moviepy.editor import AudioFileClip, ImageClip, concatenate_videoclips
from moviepy.audio.AudioClip import CompositeAudioClip
from PIL import Image, ImageDraw, ImageFont


WIDTH = 1280
HEIGHT = 720
SCENE_SECONDS = 10
SCENE_COUNT = 6
FPS = 24
OUTPUT_PATH = Path("output_youtube.mp4")

SCENES = [
    (
        "الصندوق الغامض",
        "في صباح مشمس، وجدت ليلى صندوقا صغيرا يلمع تحت شجرة.",
        "#9BD7F5",
        "#DDF5FF",
    ),
    (
        "نجمة تطلب المساعدة",
        "فتحته بحذر، فخرجت نجمة تتلألأ وقالت: أحتاج إلى مساعدتك.",
        "#B6A1E8",
        "#F0D8FF",
    ),
    (
        "صديق جديد",
        "دعاها أرنب لطيف إلى تتبع أثر النجوم نحو التل القريب.",
        "#A9D98B",
        "#E6F4C9",
    ),
    (
        "أثر النجوم",
        "هناك، رأت ليلى النجمة العالقة بين الأغصان، فمدت يدها برفق.",
        "#F6C978",
        "#FFF0C9",
    ),
    (
        "عودة النور",
        "عادت النجمة إلى السماء، وأضاءت الحديقة كأنها عيد صغير.",
        "#F49AA5",
        "#FFE0E2",
    ),
    (
        "أجمل سحر",
        "ابتسمت ليلى؛ فعرفت أن أجمل سحر هو مساعدة الآخرين.",
        "#7EC8C4",
        "#D9F5E9",
    ),
]


def load_arabic_font(size):
    font_roots = (Path("/usr/share/fonts"),)
    preferred_names = (
        "NotoSansArabic-Regular.ttf",
        "NotoNaskhArabic-Regular.ttf",
        "DejaVuSans.ttf",
    )
    for root in font_roots:
        for name in preferred_names:
            matches = list(root.rglob(name))
            if matches:
                return ImageFont.truetype(str(matches[0]), size)
    raise FileNotFoundError(
        "No Arabic-capable font found. Install fonts-noto-core or fonts-dejavu-core."
    )


def draw_centered_arabic(draw, text, y, font, fill, stroke_width=0):
    shaped_text = get_display(arabic_reshaper.reshape(text))
    bounds = draw.textbbox((0, 0), shaped_text, font=font, stroke_width=stroke_width)
    x = (WIDTH - (bounds[2] - bounds[0])) // 2 - bounds[0]
    draw.text(
        (x, y),
        shaped_text,
        font=font,
        fill=fill,
        stroke_width=stroke_width,
        stroke_fill="#FFFFFF",
    )


def draw_star(draw, center_x, center_y, radius, fill):
    points = []
    for index in range(10):
        angle = -math.pi / 2 + index * math.pi / 5
        point_radius = radius if index % 2 == 0 else radius * 0.43
        points.append(
            (
                center_x + math.cos(angle) * point_radius,
                center_y + math.sin(angle) * point_radius,
            )
        )
    draw.polygon(points, fill=fill)


def make_scene_image(index, title, background_top, background_bottom, font, small_font):
    image = Image.new("RGB", (WIDTH, HEIGHT))
    draw = ImageDraw.Draw(image)
    top = tuple(int(background_top[offset : offset + 2], 16) for offset in (1, 3, 5))
    bottom = tuple(int(background_bottom[offset : offset + 2], 16) for offset in (1, 3, 5))
    for y in range(HEIGHT):
        ratio = y / max(HEIGHT - 1, 1)
        color = tuple(
            round(top[channel] * (1 - ratio) + bottom[channel] * ratio)
            for channel in range(3)
        )
        draw.line((0, y, WIDTH, y), fill=color)

    randomizer = random.Random(index)
    for _ in range(16):
        x = randomizer.randint(60, WIDTH - 60)
        y = randomizer.randint(100, 300)
        radius = randomizer.randint(8, 18)
        draw_star(draw, x, y, radius, "#FFF6BC")

    draw.ellipse((70, 525, 1210, 805), fill="#91C879")
    draw.ellipse((440, 510, 1000, 665), fill="#A8D98A")

    # A bright, simple treasure chest is the recurring visual anchor.
    draw.rounded_rectangle(
        (455, 395, 825, 565), radius=28, fill="#E99245", outline="#80502F", width=8
    )
    draw.rounded_rectangle(
        (425, 350, 855, 425), radius=24, fill="#FFD166", outline="#80502F", width=8
    )
    draw.rectangle((615, 400, 665, 565), fill="#F6C453")
    draw.rounded_rectangle((615, 435, 665, 485), radius=12, fill="#FFF2AE")

    if index == 2:
        # A friendly rabbit beside the chest.
        draw.ellipse((880, 425, 1040, 570), fill="#F7F1E8", outline="#876B61", width=5)
        draw.ellipse((905, 350, 950, 455), fill="#F7F1E8", outline="#876B61", width=4)
        draw.ellipse((970, 345, 1015, 455), fill="#F7F1E8", outline="#876B61", width=4)
        draw.ellipse((930, 390, 943, 403), fill="#302B2B")
        draw.ellipse((980, 390, 993, 403), fill="#302B2B")
        draw.ellipse((955, 412, 970, 425), fill="#E78D9B")

    draw.rounded_rectangle((100, 60, 1180, 175), radius=34, fill="#FFFFFF")
    draw_centered_arabic(draw, title, 82, font, "#503B67")
    draw_centered_arabic(
        draw,
        f"المشهد {index + 1} من {SCENE_COUNT}",
        625,
        small_font,
        "#315451",
    )
    return image


def synthesize_narration(client, text, output_path):
    response = client.synthesize_speech(
        input=texttospeech.SynthesisInput(text=text),
        voice=texttospeech.VoiceSelectionParams(
            language_code="ar-XA",
            ssml_gender=texttospeech.SsmlVoiceGender.FEMALE,
        ),
        audio_config=texttospeech.AudioConfig(
            audio_encoding=texttospeech.AudioEncoding.MP3,
            speaking_rate=0.95,
        ),
    )
    output_path.write_bytes(response.audio_content)


def main():
    client = texttospeech.TextToSpeechClient()
    title_font = load_arabic_font(50)
    small_font = load_arabic_font(28)
    narration_clips = []
    scene_clips = []
    final_audio = None
    final_video = None

    with tempfile.TemporaryDirectory(prefix="magic-box-video-") as temp_dir:
        temp_path = Path(temp_dir)
        try:
            for index, (title, narration, top, bottom) in enumerate(SCENES):
                image_path = temp_path / f"scene-{index + 1}.png"
                audio_path = temp_path / f"narration-{index + 1}.mp3"

                image = make_scene_image(
                    index, title, top, bottom, title_font, small_font
                )
                image.save(image_path)
                synthesize_narration(client, narration, audio_path)

                scene_clips.append(
                    ImageClip(str(image_path)).set_duration(SCENE_SECONDS)
                )
                audio_clip = AudioFileClip(str(audio_path))
                if audio_clip.duration > SCENE_SECONDS:
                    audio_clip.close()
                    raise ValueError(
                        f"Arabic narration for scene {index + 1} exceeds "
                        f"{SCENE_SECONDS} seconds; shorten the narration."
                    )
                narration_clips.append(audio_clip.set_start(index * SCENE_SECONDS))

            final_audio = CompositeAudioClip(narration_clips).set_duration(
                SCENE_SECONDS * SCENE_COUNT
            )
            final_video = concatenate_videoclips(scene_clips, method="compose")
            final_video = final_video.set_audio(final_audio)
            final_video.write_videofile(
                str(OUTPUT_PATH),
                fps=FPS,
                codec="libx264",
                audio_codec="aac",
                temp_audiofile=str(temp_path / "combined-audio.m4a"),
                remove_temp=True,
            )
        finally:
            if final_video is not None:
                final_video.close()
            if final_audio is not None:
                final_audio.close()
            for clip in narration_clips:
                clip.close()
            for clip in scene_clips:
                clip.close()


if __name__ == "__main__":
    main()
