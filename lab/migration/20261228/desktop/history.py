"""Manual exchange of one active OCR profile, without background persistence."""
from pathlib import Path
from PySide6.QtWidgets import QFileDialog, QMessageBox, QInputDialog
from PySide6.QtCore import Qt
from reference import engine
from samples import transfer

RELATIONS = {'new':'別の用途', 'same':'同じ版', 'descendant':'新しい直系の版',
             'older':'過去の版', 'branch':'分岐', 'unknown':'共通の履歴なし'}
REASONS = {'copy_unsaved':'手元に未保存の変更があります。',
           'copy_history':'直系の更新と確認できません。',
           'copy_preprocessing':'前処理が異なります。'}


class History:
    legacy_origin = False
    version = None
    saved_refs = None

    def history_dirty(self):
        # Registration and undo replace the dictionary, never mutate it.
        return self.refs is not self.saved_refs and bool(self.refs or self.version)

    def history_status(self):
        v = self.version
        name = f'{v.name}  第{v.revision}版' if v else '履歴なし'
        return name + ('  •  履歴付きで未保存' if self.history_dirty() else '')

    def save_history(self):
        v = self.version
        if not v:
            name, ok = QInputDialog.getText(self, '初めての保存', '用途名（48文字以内）')
            if not ok:
                return
        try:
            mode = 'unknown' if self.legacy_origin else 'desktop-floor-1'
            data = engine.encode(self.refs, 'text').encode()
            candidate = (v.edit(data) if v else
                         transfer.create(data, name.strip(), mode))
            if v and candidate != v and v.preprocessing == 'studio-midpoint-1':
                from dataclasses import replace
                candidate = replace(candidate, preprocessing='unknown')
            if self.write(candidate.encode().decode(), 'Digloq-history.json'):
                self.version, self.saved_refs = candidate, self.refs
                self.controls()
        except (ValueError, OSError):
            self.note.setText('保存できません。用途名、見本、検証環境を確認してください。')

    def load_history(self):
        path = QFileDialog.getOpenFileName(self, '履歴付き見本を選ぶ', '', 'JSON (*.json)')[0]
        if not path:
            return
        try:
            with Path(path).open('rb') as stream:
                data = stream.read(transfer.MAX_BYTES + 1)
            plan = transfer.preview(self.version, data, dirty=self.history_dirty())
            v = plan.incoming
            if plan.action == 'unchanged':
                self.note.setText('同じ版です。手元の編集は維持しました。')
                return
            if plan.action == 'add' and self.history_dirty():
                self.note.setText('別の用途を開く前に、手元の見本を履歴付きで保存してください。')
                return
            summary = (f'受信：{v.name}  第{v.revision}版（{len(transfer.entries(v))}件）'
                       f'\n前処理：{v.preprocessing} → この端末では desktop-floor-1'
                       f'\n手元：{self.history_status()}\n関係：{RELATIONS[plan.relation]}')
            if plan.common_revision is not None:
                summary += f'（共通の第{plan.common_revision}版）'
            if plan.action != 'add':
                summary += f'\n保存版との比較：受信のみ {plan.added}件 ／ 手元のみ {plan.removed}件'
            copy = plan.action in REASONS
            if copy:
                summary += '\n' + REASONS[plan.action] + '\n手元を維持し、受信版を別用途の初版として保存しますか？'
            else:
                summary += '\n現在の見本・取消履歴・編集中の結果を置き換えますか？\nファイルには保存しません。'
            dialog = QMessageBox(self)
            dialog.setWindowTitle('履歴付き見本の確認')
            dialog.setTextFormat(Qt.PlainText)
            dialog.setText(summary)
            dialog.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
            dialog.setDefaultButton(QMessageBox.No)
            if dialog.exec() != QMessageBox.Yes:
                return
            result = transfer.apply(plan, self.version, dirty=self.history_dirty(), confirm=True)
            if copy:
                self.write(result[-1].encode().decode(), 'Digloq-copy.json')
                return
            refs = v.references()
            self.replace(refs, False)
            self.legacy_origin = False
            self.version, self.saved_refs = v, refs
            self.controls()
            self.note.setText('見本をメモリに読み込みました。保存は手動です。')
        except (ValueError, OSError):
            self.note.setText('取り込めません。履歴付きJSON、検証環境、手元の変更を確認してください。')
