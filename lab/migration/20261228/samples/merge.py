"""Three-way, addition-only import. Never infer missing base samples from UUIDs."""
from dataclasses import replace
from uuid import uuid4
from samples import compact, transfer


def key(row):
    return row[:1] + row[2:]


def candidates(local, remote, base):
    relation, common = transfer.lineage(local, remote)
    if relation != 'branch' or base.revision != common:
        raise ValueError('共通の版を選んでください。')
    for side in (local, remote):
        if transfer.lineage(base, side) != ('descendant', common):
            raise ValueError('共通の版のIDまたは履歴が一致しません。')
    original = transfer.entries(base)
    here = transfer.entries(local)
    there = transfer.entries(remote)
    if not original <= here or not original <= there:
        raise ValueError('共通の見本に削除または変更があります。追加だけの分岐が対象です。')
    return tuple(row for row in compact.records(remote.samples) if key(row) not in here)


def merge(local, remote, base, selected):
    available = candidates(local, remote, base)
    chosen = set(selected)
    if not chosen or not chosen.issubset(available):
        raise ValueError('追加する見本を選び直してください。')
    groups = {}
    for row in compact.records(local.samples):
        groups.setdefault(row[0], []).append(row)
    for row in available:
        if row in chosen:
            group = groups.setdefault(row[0], [])
            if len(group) >= 8:
                raise ValueError(f'{chr(row[0])} は8件までです。')
            group.append(row)
    mode = local.preprocessing if local.preprocessing == remote.preprocessing else 'unknown'
    return replace(local, samples=b''.join(row for group in groups.values() for row in group),
                   revision=local.revision+1, revision_id=str(uuid4()), preprocessing=mode,
                   parent_revision_id=local.revision_id,
                   ancestors=(local.revision_id, *local.ancestors[:transfer.MAX_ANCESTORS-1]))
