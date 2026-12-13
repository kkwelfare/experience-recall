"""Local decision families. No conversation text leaves this process."""
import re


def route(text):
    # Match the request, never link targets or Slack link labels.
    if not text or len(text) > 1600:
        return []
    text = re.sub(r'<https?://[^<>\n]*>|https?://[^\s<>]+', ' ', text, flags=re.I).strip()
    def has(pattern):
        return re.search(pattern, text, re.I) is not None
    if not text or has(r'Cronjob Response:|```|^/|\[(?:kanban|important|background|system|context comp|async |cron|task |still in |out-of-band)|仕組み|とは何|意味は|どういう|翻訳して|例文|ルールを説明'):
        return []
    if has('という文を|という表現を|言い換えて|返信文|以下の返信|以下の文章を要約|不自然ではない|(?:プラグイン|サービス)を停止|セッション区切|記述を見た|今回はOK'):
        return []
    visual = has('動画|映像|手のひら|手首|ひじ|肘|ポーズ|アニメ|コマ|モーション|ジェスチャ|画面の?遷移|フレーム|眉毛|口パク|口元|口の形|表情|指先|顔の向き')
    layout = has('スライド|レイアウト|見出し|図表|画面|バナー|チラシ|資料|PDF|ページ|印刷|パンフ|字幕')
    image = has('画像|挿絵|イラスト|絵柄|作画')
    asset = visual or layout or image or has('原稿|デザイン|教材|段落|表紙|グラフ|台本')
    revise = has('直し|直す|直せ|修正|調整|整え|ととのえ|確認|仕上|完成|キレイに|綺麗に|チェック|見直|差し替|変更して|検証|比較して|崩れ|ずれ|ズレ|切れて|重なって|変わって|校正通|校正を通|校正かけ|校正に回')
    # Explicit exclusions always outrank visual similarity. Never infer approval.
    if asset and has('取りやめ|やめてお|なしにして|外して|除外して|不要にな|やめよう|やめる|いったん外す') and not has('外さない|外してほしくない|やめない'):
        return ['retired','coverage'] if revise else ['retired']
    if asset and revise and has('あえて|意図的|そのまま|変えない|維持して|違いを残|わざと'):
        return ['intent','coverage']
    if has('(?:元の|中断|変更|間違|作業).{0,30}再開|採用済み|元の版|前の版|前のバージョン|前回の続き|前の案') and has('どこまで|引き継|戻し|版のまま|維持|続きから|再開して|前提|間違|やり直'):
        return ['scope']
    if has('Jev|補助判定|自動判定') and has('止められ|停止.{0,30}(?:原因|なぜ|誤|優先|判断|再試行|アンブロック)|誤判定|低確信|判定失敗|判断の根拠'):
        return ['advisor']
    if has('同じ|何度も|繰り返') and has('エラー|堂々巡り|失敗|やり直し|直らない|再発'):
        return ['loop']
    if has('本番環境|設定|プラグイン|plugin|連携|接続|モデル|gateway|再起動|公開版|ログイン|接続先') and has('切り替えでき|反映され|動作確認|有効にな|使えない|つながら|繋がら|切り替わった|読み込まれ|稼働確認|(?:ログイン|接続)(?:が)?切れ'):
        return ['live']
    if layout and has('文字|余白|行間') and has('等間隔|左寄せ|右寄せ|中央揃え|はみ出|重なって|見切れ'):
        return ['layout']
    if has('絵|イラスト|画像') and has('描き直|描きなお') and not has('不要|しないで'):
        return ['image']
    if has('表情|眉|顔の向き') and has('動作の後|動作の前|一瞬|切り替わ|途中で'):
        return ['sequence']
    if has('抑揚|イントネーション|音声|発音|読み上げ|アクセント') and has('おかし|変な|不自然|違和感|聞き比べ|聴き比べ|途切れ|音飛び|直し|修正') and not has('口パク|口の形'):
        return ['voice']
    if has('口パク|口元|口の形|口形|口が|口の動き|口を閉じ|唇') and has('ずれ|ズレ|合わな|違和感|ちらつ|不自然|変な|動か|少な|修正|直し|合ってな|なっている|パカパカ'):
        return ['mouth','sequence'] if visual else ['mouth']
    if has('(?:手|腕|指|頭|眉|顔)が(?:ずっと動|動き続け|止まらな)'):
        return ['sequence']
    if visual and has('くるくる|向き|瞬間|前後|跳ね|途中|切り替|カク|反転|ぎこち|滑らか|なめらか|ちらつ|連続|一瞬|途切れ') and (revise or has('くるくる|跳ね|ぎこち|カク|ちらつ|おかし|反転する|一瞬|途切れ|滑らかじゃ')):
        return ['sequence']
    if image and not has('だけ変えたい|だけの話|指定しない|描き直しは不要') and has('参照|絵柄|色味|ノイズ|作り直|描き直|部分修正|だけ変え|差し替え') and (revise or has('違う|怖|ノイズ|変えたい|変えて|間違')):
        return ['image']
    if layout and revise and has('余白|行間|重な|文字|はみ出|見切|読みにく|改行|配置|行送り|レイアウト|文字切れ'):
        return ['layout','coverage']
    if not has('配信後|配信済み|校正の手順|ルーティン') and has('原稿|台本|本文|記事|資料|用語|引用') and has('推測|根拠|出典|原文|意味が|混同|わかりにく|分かりにく|誤解|何を指') and revise:
        return ['source']
    if has('だけ変えたい|だけの話|どっちかだけしか'):
        return []
    if (asset and revise and has('だけ|ほかの|他の|全部|残り|一部|全体|ほかも|段差|つなぎ|接続|継ぎ目|隙間|修正済|直った')) or has('(?:全部|すべて|全て|とも).{0,6}校正(?:通|を通|かけ|に回)'):
        return ['coverage']
    return []