"""Explicit per-sample selection for two saved branches."""
from collections import Counter
from pathlib import Path
from PySide6.QtCore import Qt, QSize, QTimer
from PySide6.QtGui import QIcon, QImage, QPixmap
from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QLabel, QListWidget,
                               QListWidgetItem, QVBoxLayout, QPushButton, QFileDialog, QPlainTextEdit)
from samples import compact, transfer
from desktop.evaluation import evaluate, Report


class Selection(QDialog):
    def __init__(self, parent, plan, rows):
        super().__init__(parent)
        self.setWindowTitle('分岐した見本の追加')
        self.rows = rows
        self.plan = plan
        self.job = None
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.advance)
        self.finished.connect(self.stop_check)
        self.counts = Counter(row[0] for row in compact.records(plan.current.samples))
        layout = QVBoxLayout(self)
        mode = ('前処理が異なるため、統合後は「不明」と記録します。'
                if plan.current.preprocessing != plan.incoming.preprocessing else '')
        layout.addWidget(QLabel(f'共通の第{plan.common_revision}版から分岐した見本です。\n'
            '受信分から追加するものを選んでください。重複は除外済みです。\n'
            '手元の版を親として新しいJSONに保存します。'+mode))
        self.listing = QListWidget()
        self.listing.setIconSize(QSize(40,64))
        layout.addWidget(self.listing)
        for row in rows:
            label, _, ratio = compact.HEADER.unpack_from(row)
            mask = compact.expand(row)[label.decode()][0][0]
            image = QImage((~mask * 255).astype('uint8').tobytes(),20,32,20,
                           QImage.Format_Grayscale8).copy()
            icon = QIcon(QPixmap.fromImage(image).scaled(40,64))
            slots = 8-self.counts[row[0]]
            item = QListWidgetItem(icon, f'{chr(row[0])}    幅 / 高さ {ratio:.3f}    空き {slots}件')
            item.setCheckState(Qt.Unchecked)
            if not slots:
                item.setFlags(Qt.NoItemFlags)
            self.listing.addItem(item)
        self.status = QLabel()
        layout.addWidget(self.status)
        self.check = QPushButton('検証用の履歴付きJSONで統合前後を比較')
        self.check.clicked.connect(self.compare)
        layout.addWidget(self.check)
        self.source = QLabel()
        self.source.setTextFormat(Qt.PlainText)
        self.source.setWordWrap(True)
        layout.addWidget(self.source)
        self.report = QPlainTextEdit()
        self.report.setReadOnly(True)
        self.report.setMaximumHeight(210)
        self.report.setPlaceholderText('任意の確認です。学習に使っていない正解付き見本を選んでください。')
        layout.addWidget(self.report)
        self.resize(625, 690)
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        self.save = buttons.button(QDialogButtonBox.Save)
        self.save.setText('保存先を選ぶ')
        buttons.button(QDialogButtonBox.Cancel).setText('取消')
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.listing.itemChanged.connect(self.refresh)
        self.refresh()

    def selected(self):
        return [row for i,row in enumerate(self.rows)
                if self.listing.item(i).checkState()==Qt.Checked]

    def refresh(self):
        selected = self.selected()
        counts = self.counts + Counter(row[0] for row in selected)
        full = '、'.join(chr(k) for k,n in counts.items() if n>8)
        self.status.setText(f'{full} は8件までです。選択を減らしてください。' if full else
                            f'追加 {len(selected)}件 ／ 保存後 {sum(counts.values())}件')
        self.stop_check()
        self.source.clear()
        self.report.clear()
        self.save.setEnabled(bool(selected) and not full)
        self.check.setEnabled(self.save.isEnabled())

    def stop_check(self):
        self.timer.stop()
        self.job = None

    def compare(self):
        path = QFileDialog.getOpenFileName(self,'正解付きの検証用見本を選ぶ','','JSON (*.json)')[0]
        if not path:
            return
        self.report.clear()
        self.source.setText('検証用ファイル：'+Path(path).name)
        try:
            with open(path,'rb') as stream:
                raw = stream.read(transfer.MAX_BYTES+1)
        except OSError:
            self.report.setPlainText('ファイルを開けません。')
            return
        use_rust = bool(self.parent() and self.parent().rust.isChecked())
        self.job = evaluate(self.plan, self.selected(), raw, use_rust)
        self.check.setEnabled(False)
        self.save.setEnabled(False)
        self.timer.start(1)

    def advance(self):
        if self.job is None:
            return
        try:
            result = next(self.job)
            if not isinstance(result, Report):
                self.report.setPlainText('比較中　%d / %d' % result)
                return
            text = result.summary()+'\n変化した判定（? は保留）\n'+result.details()
        except (ValueError,OSError) as error:
            if isinstance(error, OSError):
                text = '比較できません。履歴付きJSONと検証環境を確認してください。'
            else:
                text = str(error)
        self.stop_check()
        self.report.setPlainText(text)
        self.check.setEnabled(True)
        self.save.setEnabled(True)
