"""Manual exchange of one active OCR profile, without background persistence."""
from collections import Counter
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


def differences(plan):
    before = transfer.entries(plan.current)
    after = transfer.entries(plan.incoming)
    lines = []
    for label, records in [('受信のみ', after-before), ('手元のみ', before-after)]:
        counts = Counter(chr(row[0]) for row in records)
        if counts:
            lines.append(label+'：'+'、'.join(f'{key} × {counts[key]}' for key in sorted(counts)))
    return '\n'.join(lines)


class History:
    # Top-level windows must outlive the opener and release their models on close.
    _received = {}

    def activate_version(self, v):
        refs = v.references()
        self.replace(refs, False)
        self.legacy_origin = False
        self.version, self.saved_refs = v, refs
        self.controls()
        self.note.setText('見本をメモリに読み込みました。保存は手動です。')

    def open_received(self, v):
        window = type(self)()
        window.setAttribute(Qt.WA_DeleteOnClose)
        window.switch(1)
        window.activate_version(v)
        window.setWindowTitle(f'Digloq  •  受信版  {v.name}')
        window.note.setText('受信版の履歴を維持しています。元の画面に変更はありません。')
        key = id(window)
        History._received[key] = window
        window.destroyed.connect(lambda *_: History._received.pop(key, None))
        window.show()
        return window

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

    def merge_branch(self, plan):
        from desktop.merge import Selection
        from samples.merge import candidates, merge
        path = QFileDialog.getOpenFileName(self, f'共通の第{plan.common_revision}版を選ぶ', '', 'JSON (*.json)')[0]
        if not path:
            return
        with Path(path).open('rb') as stream:
            base = transfer.decode(stream.read(transfer.MAX_BYTES+1))
        try:
            rows = candidates(plan.current, plan.incoming, base)
            if not rows:
                self.note.setText('受信した見本はすべて登録済みです。')
                return
            selection = Selection(self, plan, rows)
            if not selection.exec():
                return
            if self.version != plan.current or self.history_dirty():
                raise ValueError('手元の変更を保存してから、もう一度確認してください。')
            version = merge(plan.current, plan.incoming, base, selection.selected())
            target = QFileDialog.getSaveFileName(self, '統合版を新規保存', 'Digloq-merged.json', 'JSON (*.json)',
                                                options=QFileDialog.DontConfirmOverwrite)[0]
            if not target:
                return
            if self.version != plan.current or self.history_dirty():
                raise ValueError('手元の変更を確認してください。')
            try:
                with Path(target).open('xb') as output:
                    output.write(version.encode())
            except FileExistsError:
                self.note.setText('既存のファイルは変更しません。新しい名前を選んでください。')
            except OSError:
                self.note.setText('保存できません。保存先に未完成のファイルが残る場合があります。')
            else:
                self.note.setText('統合版を保存しました。手元の画面は変更していません。')
        except ValueError as error:
            self.note.setText(str(error))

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
            details = differences(plan) if plan.action != 'add' else ''
            separate = plan.relation == 'descendant' and not plan.removed and plan.added > 0
            copy = plan.action in REASONS
            if copy:
                summary += '\n' + REASONS[plan.action] + '\n別用途に複製すると新しい初版になり、元の履歴は引き継ぎません。'
            else:
                summary += '\n現在の見本・取消履歴・編集中の結果を置き換えますか？\nファイルには保存しません。'
            if separate:
                summary += '\n「別画面で開く」は双方の履歴を保ち、手元の編集も残します。'
            if v.preprocessing == 'unknown':
                summary += '\n受信版の前処理は不明です。認識結果が変わる場合があります。'
            branch = plan.relation == 'branch' and not plan.dirty and plan.added > 0
            if branch:
                summary += '\n追加する見本を選ぶには、共通の版のJSONが必要です。'
            dialog = QMessageBox(self)
            dialog.setWindowTitle('履歴付き見本の確認')
            dialog.setTextFormat(Qt.PlainText)
            dialog.setText(summary)
            if details:
                dialog.setDetailedText(details)
            buttons = QMessageBox.Yes | QMessageBox.No
            if separate:
                buttons |= QMessageBox.Open
            if branch:
                buttons |= QMessageBox.Apply
            dialog.setStandardButtons(buttons)
            if branch:
                dialog.button(QMessageBox.Apply).setText('追加する見本を選ぶ')
            dialog.button(QMessageBox.Yes).setText('別用途に複製して保存' if copy else '取り込む')
            dialog.button(QMessageBox.No).setText('取消')
            if separate:
                dialog.button(QMessageBox.Open).setText('別画面で開く')
            dialog.setDefaultButton(QMessageBox.No)
            choice = dialog.exec()
            if branch and choice == QMessageBox.Apply:
                self.merge_branch(plan)
                return
            if separate and choice == QMessageBox.Open:
                if self.version != plan.current or self.history_dirty() != plan.dirty:
                    raise ValueError('review again')
                self.open_received(v)
                return
            if choice != QMessageBox.Yes:
                return
            result = transfer.apply(plan, self.version, dirty=self.history_dirty(), confirm=True)
            if copy:
                self.write(result[-1].encode().decode(), 'Digloq-copy.json')
                return
            self.activate_version(v)
        except transfer.TransferError as error:
            self.note.setText(str(error))
        except (ValueError, OSError):
            self.note.setText('取り込めません。履歴付きJSON、検証環境、手元の変更を確認してください。')
