"""Explicit per-sample selection for two saved branches."""
from collections import Counter
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QIcon, QImage, QPixmap
from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QLabel, QListWidget,
                               QListWidgetItem, QVBoxLayout)
from samples import compact


class Selection(QDialog):
    def __init__(self, parent, plan, rows):
        super().__init__(parent)
        self.setWindowTitle('分岐した見本の追加')
        self.resize(530, 520)
        self.rows = rows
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
        self.save.setEnabled(bool(selected) and not full)
