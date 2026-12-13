import hashlib
import json
from pathlib import Path
import re
import unicodedata

WIKI = Path(__file__).resolve().parent
INDEX = Path(__file__).with_name('reviewed.json')
# Only static, non-identifying messages can reach the host. No source text is interpolated.
ADVICE = {
    'coverage': '再確認した箇所と未解決の箇所を区別。同じ版で未確認の部分まで修正済みとは扱わない。',
    'sequence': '動きの違和感は静止画だけで判断せず、向きが切り替わる前後を続けて比較する。',
    'retired': '今回取りやめた要素を以前の完了条件から戻さない。残す要素と変更対象を分ける。',
    'layout': '寸法だけでは読みやすさを確認できない。修正後の表示で文字の重なりと余白を確認する。',
    'intent': '意図的な違いを不具合として消さない。変更しない部分と今回の修正箇所を区別する。',
}


if __package__:
    from .decision import route as candidates
else:
    from decision import route as candidates


def load_cards():
    try:
        cards = json.loads(INDEX.with_name('cards.json').read_text(encoding='utf-8'))
        digests = json.loads(INDEX.with_name('digests.json').read_text(encoding='utf-8'))
        return {k:v for k,v in cards.items() if isinstance(v,str) and k not in ADVICE
                and len(v)<=160 and hashlib.sha256(v.encode()).hexdigest()==digests.get(k)}
    except (OSError,ValueError,TypeError,AttributeError):
        return {}


EXTRA = load_cards()
ADVICE.update(EXTRA)


def recall(text, wiki=WIKI, index=INDEX):
    ids = candidates(unicodedata.normalize('NFKC', text).strip())
    if not ids:
        return []
    return verified(ids, wiki, index)


def verified(ids, wiki=WIKI, index=INDEX):
    anchors = json.loads(index.read_text(encoding='utf-8'))
    selected, cache = [], {}
    for key in ids:
        if len(selected) >= 2:
            break
        if key in EXTRA:
            selected.append(key)
            continue
        if key not in anchors:
            continue
        path, digest = anchors[key]
        if not re.fullmatch(r'(ops|docs)/[a-z0-9-]+\.md', path):
            continue
        source = wiki / path
        if path not in cache:
            resolved = source.resolve(strict=True)
            if not resolved.is_relative_to(wiki.resolve()) or not resolved.is_file() or resolved.stat().st_size > 512000:
                continue
            lines = resolved.read_text(encoding='utf-8').splitlines()
            cache[path] = {hashlib.sha256(line.strip().encode()).hexdigest() for line in lines}
        if digest in cache[path]:
            selected.append(key)
    return selected


def before_turn(*, user_message='', session_id='', turn_id='', platform='', sender_id='', **kwargs):
    if platform not in ('discord', 'slack') or not (sender_id and session_id and turn_id):
        return None
    if not isinstance(user_message, str) or len(user_message) > 10000:
        return None
    if re.match(r'^\[(kanban|system|important|background|async |cron|task |still in |context comp)',user_message.strip(),re.I):
        return None
    text = user_message.split('\n\n{"request_goal":', 1)[0].split('\nJev purpose advisory', 1)[0]
    text = re.sub(r'^\[[^\]\n]{1,60}\] ', '', text, count=1)
    try:
        ids = recall(text)
        if ids:
            return {'context': '参考例（承認・必須条件ではない。今回の指示と実物を優先）：' + ' '.join(ADVICE[k] for k in ids)}
    except (OSError, ValueError, TypeError, KeyError, RuntimeError):
        return None
    return None