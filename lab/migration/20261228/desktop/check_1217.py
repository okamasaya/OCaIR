"""Local, opt-in replay of a single user-supplied frame. No extraction to disk."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import sys
from zipfile import ZipFile
from desktop.main import QApplication, Desktop, QImage, Qt, core, pixels
from desktop.segmentation import segment

# x start, exclusive x end, scale, stop, count, can register manually entered "56"
CASES = [
    (214,228,1,'height',0,False),
    (214,228,2,None,2,True),
    (215,228,2,'edge',0,False),
    (214,229,2,'height',0,False),
    (214,221,2,None,1,False),
]


def replay(path):
    app = QApplication.instance() or QApplication([])
    with ZipFile(path) as archive:
        frame = archive.getinfo('1217/1217_0500.jpg')
        if frame.file_size > 8_000_000:
            raise ValueError('Unexpected frame size')
        image = QImage.fromData(archive.read(frame))
    if (image.width(),image.height()) != (580,1071):
        raise ValueError('Expected the original 580 x 1071 frame')
    w = Desktop()
    w.switch(1)
    try:
        for start,end,scale,reason,count,enabled in CASES:
            crop = image.copy(start,15,end-start,17)
            test = crop.scaled(crop.width()*scale,crop.height()*scale,
                               Qt.IgnoreAspectRatio,Qt.FastTransformation)
            w.accept_image(test)
            rgb = pixels(test)
            _,stop = segment(rgb)
            w.result.setPlainText('56')
            print(start,end,scale,len(w.items),w.note.text(),w.answer_status.text())
            assert (stop.reason if stop else None)==reason
            assert len(w.items)==len(core.glyphs(rgb))==count
            assert w.learn.isEnabled()==enabled
            assert not w.refs
            if stop:
                assert w.note.text()==stop.guidance()
            else:
                assert f'検出 {count} ／ 入力 2' in w.answer_status.text()
            if enabled:
                w.result.setPlainText('5')
                assert not w.learn.isEnabled()
                w.result.setPlainText('56')
                assert w.learn.isEnabled()
    finally:
        w.close()


if __name__=='__main__':
    replay(sys.argv[1])
