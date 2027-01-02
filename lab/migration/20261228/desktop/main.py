from desktop import bridge
from desktop.segmentation import segment
from desktop.history import History
import sys
from pathlib import Path
from PySide6.QtCore import Qt, QRect, QThread, Signal, QSaveFile, QIODevice
from PySide6.QtGui import QImage, QImageReader, QPainter, QFont, QColor, QPen, QTextCursor
from PySide6.QtWidgets import (QCheckBox,QApplication,QWidget,QLabel,QPushButton,QVBoxLayout,
    QHBoxLayout,QPlainTextEdit,QFileDialog,QMessageBox,QFrame,QScrollArea)
from reference import engine as core
import numpy as np

FIT=Qt.KeepAspectRatio
SMOOTH=Qt.SmoothTransformation
QImageReader.setAllocationLimit(160)

def check_answer(text, count):
    """Check registration input without inferring the intended transcription."""
    if not count:
        return False, ''
    prefix = f'検出 {count} ／ 入力 {len(text)}　'
    if not text:
        return False, prefix+'画像の文字を半角英数字で入力してください。'
    for i,ch in enumerate(text,1):
        if ch == '?':
            return False, prefix+f'{i}文字目が保留です。画像と照合して修正してください。'
        if ch.isspace():
            return False, prefix+f'{i}文字目の空白・改行を取り除いてください。'
        if not (ch.isascii() and ch.isalnum()):
            return False, prefix+f'{i}文字目を半角英数字に直してください。'
    if len(text) < count:
        return False, prefix+'入力が少ないため、入力漏れや余分な切り出しがないか確認してください。'
    if len(text) > count:
        return False, prefix+'入力が多いため、入力内容と画像の字間・切り出し範囲を確認してください。'
    return True, prefix+'文字数が一致しました。文字と順序も画像で確認してください。'


def pixels(img):
    raw=img.convertToFormat(QImage.Format_RGB888)
    return np.frombuffer(raw.constBits(),np.uint8).reshape(raw.height(),-1)[:,:raw.width()*3].reshape(raw.height(),raw.width(),3).copy()

def sample(value):
    img=QImage(max(280,len(value)*56+48),132,QImage.Format_RGB32)
    img.fill(QColor('white'))
    with QPainter(img) as p:
        p.setPen(QColor('#132742'))
        f=QFont('Consolas' if sys.platform=='win32' else 'DejaVu Sans Mono')
        f.setPixelSize(60)
        p.setFont(f)
        for i,c in enumerate(value):
            p.drawText(QRect(24+i*56,0,56,132),Qt.AlignCenter,c)
    return img

def shape(index):
    img=QImage(400,240,QImage.Format_RGB32)
    img.fill(QColor('#eef3f9'))
    with QPainter(img) as p:
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor('#087769' if index!=1 else '#b05629'))
        if index==1:
            p.drawRect(120,40,160,160)
        else:
            p.drawEllipse(120,40,160,160)
        if index==2:
            p.setBrush(QColor('#eef3f9'))
            p.drawRect(199,85,42,42)
    return img

def label(text='',name=''):
    w=QLabel(text)
    w.setTextFormat(Qt.PlainText)
    w.setWordWrap(name not in ('brand','light','section'))
    w.setObjectName(name)
    return w

def button(title,action,style=''):
    b=QPushButton(title)
    b.setObjectName(style)
    b.clicked.connect(lambda:action())
    b.setCursor(Qt.PointingHandCursor)
    return b

def row(*widgets):
    line=QHBoxLayout()
    for w in widgets:
        line.addWidget(w)
    return line

def card(layout):
    panel=QFrame()
    panel.setObjectName('card')
    lay=QVBoxLayout(panel)
    lay.setContentsMargins(20,18,20,18)
    lay.setSpacing(9)
    layout.addWidget(panel,1)
    return lay

class Preview(QLabel):
    selected=Signal(QRect)
    def __init__(self):
        super().__init__()
        self.setAlignment(Qt.AlignCenter)
        self.setMinimumSize(285,168)
        self.setObjectName('preview')
        self.setCursor(Qt.CrossCursor)
        self.start=None
        self.source=QImage()
    def display(self,img):
        self.start=None
        self.source=img
        self.update()
    def target(self):
        size=self.source.size().scaled(self.size(),FIT)
        rect=QRect(0,0,size.width(),size.height())
        rect.moveCenter(self.rect().center())
        return rect
    def paintEvent(self,event):
        super().paintEvent(event)
        with QPainter(self) as p:
            if self.source.isNull():
                p.setPen(QColor('#49647b'))
                p.drawText(self.rect(),Qt.AlignCenter,'画像をここにドロップ\nまたは「画像を開く」')
                return
            p.setRenderHint(QPainter.SmoothPixmapTransform)
            p.drawImage(self.target(),self.source)
            if self.start is not None:
                p.setPen(QPen(QColor('#009784'),2))
                p.setBrush(QColor(10,150,132,45))
                p.drawRect(QRect(self.start,self.end).normalized())
    def mousePressEvent(self,e):
        if not self.source.isNull() and self.target().contains(e.position().toPoint()):
            self.start=self.end=e.position().toPoint()
    def mouseMoveEvent(self,e):
        if self.start is not None:
            self.end=e.position().toPoint()
            self.update()
    def mouseReleaseEvent(self,e):
        if self.start is None:
            return
        t=self.target()
        r=QRect(self.start,e.position().toPoint()).normalized().intersected(t)
        self.start=None
        self.update()
        if min(r.width(),r.height())>6:
            sx=self.source.width()/t.width()
            sy=self.source.height()/t.height()
            self.selected.emit(QRect(int((r.x()-t.x())*sx),int((r.y()-t.y())*sy),
                                     max(1,round(r.width()*sx)),max(1,round(r.height()*sy))))

class Reader(QThread):
    reply=Signal(str)
    def __init__(self,img):
        super().__init__()
        self.img=img
        self.error=False
    def run(self):
        try:
            img=self.img
            if img.width()<1600 and img.height()<1000:
                img=img.scaled(img.width()*2,img.height()*2,FIT,SMOOTH)
            value=core.ocr(pixels(img))
        except Exception:
            value=''
            self.error=True
        self.reply.emit(value)

class Desktop(QWidget, History):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Digloq Desktop   •   0.1 preview')
        self.resize(1100,760)
        self.setAcceptDrops(True)
        self.models={'text':{},'image':{}}
        self.undo={'text':None,'image':None}
        self.demo=None
        self.job=None
        self.original=self.img=QImage()
        self.items=[]
        root=QVBoxLayout(self)
        root.setContentsMargins(0,0,0,0)
        head=QFrame()
        head.setObjectName('header')
        bar=QHBoxLayout(head)
        bar.setContentsMargins(28,13,28,13)
        bar.addWidget(label('Digloq   /   Desktop','brand'))
        bar.addStretch()
        bar.addWidget(label('●  端末内処理     自動保存なし','light'))
        root.addWidget(head)
        sc=QScrollArea()
        sc.setWidgetResizable(True)
        root.addWidget(sc)
        self.body=QWidget()
        sc.setWidget(self.body)
        main=QVBoxLayout(self.body)
        main.setSpacing(10)
        main.setContentsMargins(28,16,28,22)
        self.tabs=[button(s,lambda k=k:self.switch(k)) for k,s in enumerate(
            ['文章を読む','英数字を教える','画像を比べる'])]
        for b in self.tabs:
            b.setCheckable(True)
        main.addLayout(row(*self.tabs))
        main.addSpacing(4)
        self.title=label('','title')
        self.hint=label()
        self.tryit=button('練習画像で試す',self.practice,'primary')
        intro=QVBoxLayout()
        intro.addWidget(self.title)
        intro.addWidget(self.hint)
        line=QHBoxLayout()
        line.addLayout(intro,1)
        line.addWidget(self.tryit)
        main.addLayout(line)
        pair=QHBoxLayout()
        pair.setSpacing(16)
        main.addLayout(pair,1)
        left,right=card(pair),card(pair)
        self.preview=Preview()
        self.preview.selected.connect(self.crop)
        left.addWidget(label('01    読み取り範囲','section'))
        left.addWidget(self.preview,1)
        left.addWidget(label('画像の上をドラッグすると、その部分を拡大できます。'))
        self.restore=button('全体に戻す',self.whole)
        left.addLayout(row(button('画像を開く',self.open_image),button('貼り付け',self.paste),self.restore))
        self.caption=label('','section')
        right.addWidget(self.caption)
        self.result=QPlainTextEdit()
        self.result.setAcceptDrops(False)
        self.result.setAccessibleName('認識結果または画像名')
        self.result.setMinimumHeight(68)
        self.result.textChanged.connect(self.edited)
        right.addWidget(self.result,1)
        self.answer_status=label()
        self.answer_status.setAccessibleName('登録前の文字数と入力内容の確認')
        right.addWidget(self.answer_status)
        self.rust=QCheckBox("次の文字判定に Rust を使う（試験版）")
        right.addWidget(self.rust)
        self.details=label()
        self.details.setTextInteractionFlags(Qt.TextSelectableByMouse)
        right.addWidget(self.details)
        self.learn=button('見本に追加',self.learn_now,'primary')
        self.read=button('読み取る',self.run,'primary')
        self.copy=button('コピー',self.copy_text)
        self.save=button('結果を保存',self.save_text)
        right.addLayout(row(self.read,self.learn,self.copy,self.save))
        self.tools=QFrame()
        tools=QHBoxLayout(self.tools)
        tools.setContentsMargins(0,0,0,0)
        self.count=label()
        tools.addWidget(self.count,1)
        self.back=button('登録を戻す',self.revert)
        self.importer=button('見本を開く',self.load_model)
        self.exporter=button('見本を保存',self.save_model)
        self.erase=button('見本を消去',self.erase_model)
        for b in (self.back,self.importer,self.exporter,self.erase):
            tools.addWidget(b)
        main.addWidget(self.tools)
        self.history_bar=QFrame()
        history=QHBoxLayout(self.history_bar)
        history.setContentsMargins(0,0,0,0)
        self.history_label=label()
        self.history_label.setTextFormat(Qt.PlainText)
        history.addWidget(self.history_label,1)
        history.addWidget(button('履歴付き見本を開く',self.load_history))
        self.history_save=button('履歴付きで保存',self.save_history)
        history.addWidget(self.history_save)
        main.addWidget(self.history_bar)
        self.note=label('','note')
        self.note.setMinimumHeight(52)
        main.addLayout(row(self.note,button('画像と結果を消す',self.clear)))
        self.mode=0
        self.switch(0)

    @property
    def kind(self):
        return 'image' if self.mode==2 else 'text'
    @property
    def refs(self):
        return self.models[self.kind] if self.demo is None else self.demo

    def switch(self,k):
        if self.job or (k==self.mode and not self.img.isNull()):
            return
        if not self.img.isNull() and self.demo is None:
            if QMessageBox.question(self,'画面の切り替え','いまの画像と結果を消して移動しますか？ 見本は残ります。')!=QMessageBox.Yes:
                for i,b in enumerate(self.tabs):
                    b.setChecked(i==self.mode)
                return
        self.mode=k
        self.rust.setVisible(k==1)
        for i,b in enumerate(self.tabs):
            b.setChecked(i==k)
        self.title.setText(['画像から文章を読み取る','読めなかった文字を、次の見本に','見本と比べて、違いを探す'][k])
        self.hint.setText(['日本語・英語の印刷文字に対応。まずは練習画像で試せます。','余白と字間のある半角英数字 1 行が対象です。','同じ構図の画像を使います。分類には名前の異なる見本が2種類必要です。'][k])
        self.caption.setText(['02    読み取り結果','02    正しい文字に修正','02    照合結果と登録名'][k])
        self.result.setPlaceholderText(['ここに文章が表示されます','画像と同じ文字を入力','見本に付ける名前を入力'][k])
        self.tools.setVisible(k!=0)
        self.read.setText('再読み取り')
        self.read.setVisible(k==0)
        self.learn.setVisible(k!=0)
        self.copy.setVisible(k!=2)
        self.save.setVisible(k!=2)
        self.clear()

    def controls(self):
        ready=not self.img.isNull()
        self.tryit.setText('練習を終える' if self.demo is not None else '練習画像で試す')
        self.restore.setEnabled(ready)
        self.read.setEnabled(ready)
        self.count.setText(('練習用   ' if self.demo is not None else '')+f'見本  {len(self.refs)}種類  /  {sum(map(len,self.refs.values()))}件')
        self.history_bar.setVisible(self.mode==1 and self.demo is None)
        if self.mode==1 and self.demo is None:
            self.history_label.setText(self.history_status())
            self.history_save.setEnabled(bool(self.refs))
        self.importer.setEnabled(self.demo is None)
        self.exporter.setEnabled(bool(self.refs) and self.demo is None)
        self.erase.setEnabled(self.exporter.isEnabled())
        self.back.setEnabled((self.practice_undo if self.demo is not None else self.undo[self.kind]) is not None)
        self.edited()

    def edited(self):
        raw=self.result.toPlainText()
        text=raw.strip()
        valid,message=check_answer(raw,len(self.items)) if self.mode==1 else (False,'')
        self.answer_status.setVisible(bool(message))
        self.answer_status.setText(message)
        self.learn.setEnabled(valid if self.mode==1 else bool(self.mode==2 and text and self.items))
        for b in (self.copy,self.save):
            b.setEnabled(bool(text))

    def clear(self):
        self.demo=None
        self.practice_undo=None
        self.img=self.original=QImage()
        self.preview.display(self.img)
        self.result.clear()
        self.details.clear()
        self.details.setToolTip('')
        self.items=[]
        self.note.setText('画像のみ消去しても、登録した見本は閉じるまで残ります。' if self.refs and self.mode else '画像を開くか、練習画像を選んでください。')
        self.controls()

    def practice(self):
        if self.demo is not None:
            self.clear()
            return
        if not self.img.isNull() and QMessageBox.question(self,'練習','作業中の画像と結果を消して練習しますか？ 見本は残ります。')!=QMessageBox.Yes:
            return
        self.demo={}
        self.practice_undo=None
        if self.mode==1:
            truth='0123456789AB'
            self.demo=core.register({},core.glyphs(pixels(sample(truth))),truth,'text')[0]
            img=sample('ABX012')
        elif self.mode==2:
            self.demo={'丸':[self.feature(shape(0))],'四角':[self.feature(shape(1))]}
            img=shape(2)
        else:
            img=QImage(940,238,QImage.Format_RGB32)
            img.fill(QColor('white'))
            with QPainter(img) as p:
                p.setPen(QColor('#142941'))
                font=p.font()
                font.setPixelSize(46)
                p.setFont(font)
                p.drawText(38,93,'本日の運行情報')
                p.drawText(38,172,'東京駅　12時30分 発車予定')
        self.original=img
        self.whole()

    def open_image(self,path=None):
        if not path:
            path=QFileDialog.getOpenFileName(self,'画像を選ぶ','','画像 (*.png *.jpg *.jpeg *.bmp *.webp)')[0]
        if path:
            reader=QImageReader(path)
            reader.setAutoTransform(True)
            reader.setDecideFormatFromContent(True)
            self.accept_image(reader.read())

    def paste(self):
        self.accept_image(QApplication.clipboard().image())

    def dragEnterEvent(self,e):
        if not self.job and e.mimeData().hasUrls() and e.mimeData().urls()[0].isLocalFile():
            e.acceptProposedAction()

    def dropEvent(self,e):
        if not self.job:
            self.open_image(e.mimeData().urls()[0].toLocalFile())

    def accept_image(self,img):
        if img.isNull():
            self.note.setText('画像を開けません。PNG または JPEG を選んでください。')
            return
        self.demo=None
        self.practice_undo=None
        self.original=img.scaled(4096,4096,FIT,SMOOTH) if max(img.width(),img.height())>4096 else img
        self.whole()

    def whole(self):
        self.img=self.original
        self.run()

    def crop(self,r):
        self.img=self.img.copy(r)
        self.run()

    def feature(self,img):
        return pixels(img.scaled(48,48,Qt.IgnoreAspectRatio,SMOOTH)),img.width()/img.height()

    def run(self):
        self.preview.display(self.img)
        self.result.clear()
        self.details.clear()
        self.details.setToolTip('')
        self.items=[]
        if self.img.isNull():
            self.controls()
            return
        if self.mode==0:
            self.body.setEnabled(False)
            self.note.setText('端末内で文字を読み取っています…')
            self.job=Reader(self.img)
            self.job.reply.connect(self.receive)
            self.job.finished.connect(self.finished)
            self.job.start()
        elif self.mode==1:
            small=self.img
            if max(small.width(),small.height())>2048:
                small=small.scaled(2048,2048,FIT,SMOOTH)
            self.items,stop=segment(pixels(small))
            output,scores,backend=bridge.evaluate(self.items,self.refs,self.rust.isChecked())
            if self.refs:
                self.result.setPlainText(output)
            if not self.items:
                msg=stop.guidance()
            elif not self.refs:
                msg='画像と同じ文字を入力し「見本に追加」を押してください。'
            elif '?' in output:
                msg='読み取り時の「？」は判定保留です。' + (' 練習では X を入力します。' if self.demo is not None else '')
                cur=self.result.textCursor()
                cur.setPosition(output.index('?'))
                cur.movePosition(QTextCursor.Right,QTextCursor.KeepAnchor)
                self.result.setTextCursor(cur)
                self.result.setFocus()
            else:
                msg='画像と結果を見比べてください。間違いは修正して登録できます。'
            self.details.setText(f'{backend}   {len(output)} 文字を検出' + (f'   /   保留 {output.count("?")} 文字' if self.refs else ''))
            self.details.setToolTip('\n'.join(f'{i+1}  '+ '   '.join(f'{k}  距離 {d:.3f}' for d,k in s[:2]) for i,s in enumerate(scores)))
            self.note.setText(msg)
        else:
            self.items=[self.feature(self.img)]
            accepted,ranked,changes=core.identify(self.items[0],self.refs)
            if not ranked:
                self.details.setText('画像の名前を入力し、最初の見本を登録してください。')
            else:
                d,name,_=ranked[0]
                verdict='候補  '+accepted if accepted else '識別は保留'
                self.details.setText(f'{verdict}\n最も近い見本  {name}  /  距離 {d:.3f}\n色の差が大きい領域  {changes.mean():.1%}')
                if changes.any():
                    base=self.img.scaled(960,640,FIT,SMOOTH)
                    overlay=np.zeros((48,48,4),np.uint8)
                    overlay[changes]=[255,100,35,145]
                    with QPainter(base) as p:
                        p.drawImage(base.rect(),QImage(overlay.data,48,48,192,QImage.Format_RGBA8888))
                    self.preview.display(base)
            self.note.setText('オレンジ色は最も近い見本との色の違いです。登録には元画像を使います。' if ranked else '切り抜いてから登録することもできます。')
        self.controls()

    def receive(self,text):
        self.result.setPlainText(text)
        self.details.setText(f'{len(text)} 文字  /  誤読は直接編集できます。')
        self.note.setText('OCRを起動できません。モデルとライブラリを確認してください。' if self.job.error else
                          'コピーまたは保存を選んでください。' if text else '読み取れません。余白を含めて範囲を選び直してください。')

    def finished(self):
        self.job.deleteLater()
        self.job=None
        self.body.setEnabled(True)
        self.controls()

    def closeEvent(self,e):
        if self.job:
            e.ignore()
            self.note.setText('読み取りが終わってから閉じてください。')
        else:
            e.accept()

    def learn_now(self):
        raw=self.result.toPlainText()
        if self.mode==0 or (self.mode==1 and not check_answer(raw,len(self.items))[0]):
            return
        text=raw.strip()
        try:
            new,n,full=core.register(self.refs,self.items,text if self.mode==1 else [text],self.kind)
        except ValueError as exc:
            self.note.setText(str(exc))
            return
        if n:
            self.replace(new)
        self.note.setText(f'追加 {n} 件　上限で見送り {full} 件。'+(' 別の画像でも試してください。' if n else ' 一致・重複した見本は追加しません。'))

    def replace(self,new,remember=True):
        if self.demo is not None:
            self.practice_undo=self.demo if remember else None
            self.demo=new
        else:
            self.undo[self.kind]=self.refs if remember else None
            self.models[self.kind]=new
        self.run()

    def revert(self):
        self.replace(self.practice_undo if self.demo is not None else self.undo[self.kind],False)
        self.note.setText('直前の登録を戻しました。')

    def confirm(self):
        return not self.refs or QMessageBox.question(self,'確認','現在の見本と取消履歴を置き換えますか？')==QMessageBox.Yes

    def erase_model(self):
        if self.confirm():
            if self.kind=='text' and self.demo is None:
                self.version=self.saved_refs=None
                self.legacy_origin=False
            self.replace({},False)

    def load_model(self):
        path=QFileDialog.getOpenFileName(self,'見本を選ぶ','','JSON (*.json)')[0]
        if not path:
            return
        try:
            with open(path,'rb') as f:
                model=core.decode(f.read(15000001),self.kind)
            if self.confirm():
                if self.kind=='text':
                    self.version=self.saved_refs=None
                    self.legacy_origin=True
                self.replace(model,False)
                self.note.setText('見本を読み込みました。')
        except (ValueError,OSError):
            self.note.setText('読み込めません。見本の種類とJSON形式を確認してください。')

    def write(self,data,name):
        path=QFileDialog.getSaveFileName(self,'保存',name,'ファイル (*.'+name.split('.')[-1]+')')[0]
        if path:
            f=QSaveFile(path)
            raw=data.encode('utf-8')
            ok=f.open(QIODevice.WriteOnly) and f.write(raw)==len(raw) and f.commit()
            self.note.setText('保存しました。' if ok else '保存できませんでした。')
            return ok
        return False

    def save_model(self):
        self.write(core.encode(self.refs,self.kind),'Digloq-'+self.kind+'.json')

    def save_text(self):
        self.write(self.result.toPlainText(),'result.txt')

    def copy_text(self):
        QApplication.clipboard().setText(self.result.toPlainText())
        self.note.setText('クリップボードにコピーしました。')

STYLE="""
QWidget {background:#f0f5f8;color:#324b60;font-size:15px}
QFrame#header {background:#102f43;border:0}
QLabel {background:transparent}
QLabel#brand {font-size:22px;font-weight:700;color:white}
QLabel#light {color:#9de9d9;font-size:13px}
QLabel#title {font-size:26px;font-weight:700;color:#142f46}
QLabel#section {font-size:17px;font-weight:700;color:#142f46}
QScrollArea {border:none}
QFrame#card {background:white;border:1px solid #d6e1eb;border-radius:16px}
QLabel#preview {background:#f4f8fa;border-radius:10px;border:1px dashed #a5bac9}
QLabel#note {background:#dbf2ec;color:#07594f;padding:13px;border-radius:10px}
QPushButton {background:white;border:1px solid #bfd0d9;border-radius:8px;padding:10px 13px;font-weight:600}
QPushButton:hover {border-color:#00857c;background:#e2f5f0;color:#154c4d}
QPushButton:checked,QPushButton#primary {background:#08746b;color:white;border:1px solid #08746b}
QPushButton:disabled,QPushButton#primary:disabled {background:#edf2f6;color:#889bab;border-color:#dae5ed}
QPlainTextEdit {font-size:21px;background:#fbfdfd;border:1px solid #b2c8d5;border-radius:9px;padding:10px;selection-background-color:#b84413;selection-color:white}
"""

if __name__=='__main__':
    app=QApplication(sys.argv)
    app.setStyle('Fusion')
    app.setStyleSheet(STYLE)
    w=Desktop()
    w.show()
    sys.exit(app.exec())
