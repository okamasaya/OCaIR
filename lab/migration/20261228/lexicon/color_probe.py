"""Paired synthetic OCR trials. Print aggregate counts only."""
import json
import sys
from PIL import Image, ImageDraw, ImageFont, ImageOps
from .regions import batch

PAIRS = {
    'black_white': ('#000000', '#ffffff'),
    'white_dark': ('#ffffff', '#252535'),
    'red_pink': ('#ff3344', '#ffe9ef'),
    'red_green': ('#ff0000', '#008200'),
}
WORDS = {'jpn': ['列車遅延', '運転状況', '平常運転', '宇都宮線'],
         'eng': ['015', 'P08', 'HP999', 'EN3250']}


def variants(image):
    # Assume the top-left pixel is uniform background at one extreme.
    band = max(image.split(), key=lambda b: max(b.getextrema())-min(b.getextrema()))
    if band.getpixel((0, 0)) == band.getextrema()[0]:
        band = ImageOps.invert(band)
    return image, ImageOps.invert(image), ImageOps.autocontrast(band).convert('RGB')


def stats(refs, base, alt):
    pairs = [(a == y, b == y) for y,a,b in zip(refs, base, alt, strict=True)]
    return dict(hits=sum(b for a,b in pairs), gained=sum(b and not a for a,b in pairs),
                lost=sum(a and not b for a,b in pairs))


def run(font_path, tessdata):
    for lang, words in WORDS.items():
        for name, (fg, bg) in PAIRS.items():
            samples, refs = [], []
            for size in (11, 14, 18):
                font = ImageFont.truetype(font_path, size)
                for word in words:
                    im = Image.new('RGB', (int(font.getlength(word))+10, size+12), bg)
                    ImageDraw.Draw(im).text((5,5), word, font=font, fill=fg, anchor='lt')
                    samples.append(variants(im))
                    refs.append(word)
            base, inv, band = [batch(group, tessdata, 7, language=lang)
                               for group in zip(*samples)]
            yield dict(lang=lang, pair=name, n=len(refs), original=stats(refs,base,base)['hits'],
                       inverted=stats(refs,base,inv), channel=stats(refs,base,band))


if __name__ == '__main__':
    print(json.dumps(list(run(*sys.argv[1:])), indent=2))
