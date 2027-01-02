"""Local pipeline check on synthetic text. Not a gameplay benchmark."""
import argparse
import json
from PIL import Image, ImageDraw, ImageFont

from .game_check import SPECS, check


def render(spec, font_path):
    image = Image.new('RGB', tuple(spec['size']), 'white')
    draw = ImageDraw.Draw(image)
    for field in spec['fields']:
        text = field['reference']
        if not text:
            continue
        l, t, r, b = field['region']
        for size in range(b - t - 2, 3, -1):
            font = ImageFont.truetype(font_path, size)
            if font.getlength(text) <= r - l - 2:
                break
        draw.text(((r+l)//2, (b+t)//2), text, font=font, fill='black', anchor='mm')
    return image


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('font')
    parser.add_argument('tessdata')
    args = parser.parse_args()
    for name, spec in SPECS.items():
        result = check(spec, render(spec, args.font), args.tessdata)
        print(json.dumps(dict(synthetic=True, case=name, **result), ensure_ascii=False))
