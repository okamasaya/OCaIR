"""Opt-in GUI experiment. Stage text imports before explicit replacement."""
from pathlib import Path
import sys
from desktop.main import Desktop, QApplication, QFileDialog, QMessageBox, STYLE
from samples.legacy import DESKTOP_LIMIT, parse


class Preview(Desktop):
    def load_model(self):
        if self.kind != 'text':
            return super().load_model()
        path = QFileDialog.getOpenFileName(self,'文字見本を選ぶ','','JSON (*.json)')[0]
        if not path:
            return
        try:
            with Path(path).open('rb') as f:
                candidate = parse(f.read(DESKTOP_LIMIT+1))
        except (ValueError,OSError):
            self.note.setText('旧Lab文字見本v1/v2を読み込めません。現在の見本と編集内容を維持しました。')
            return
        summary = (f'{len(candidate)}文字、合計{sum(map(len,candidate.values()))}見本です。\n'
                   '現在の見本、取消履歴、編集中の結果を置き換えますか？')
        if QMessageBox.question(self,'文字見本の試読',summary,
                                QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:
            return
        self.replace(candidate,False)
        self.note.setText('文字見本をメモリに読み込みました。')


if __name__=='__main__':
    app=QApplication([])
    app.setStyle('Fusion')
    app.setStyleSheet(STYLE)
    window=Preview()
    window.show()
    sys.exit(app.exec())
