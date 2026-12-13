# experience-recall 0.3.0

Hermes Agent 用の日本語の判断支援プラグイン。例えば、手首だけを確認したときに、肘の未解決の問題まで修正済みと扱わないよう促します。承認や作業の停止、完了を決定する機能ではありません。

Japanese-language advisory plugin for Hermes Agent. It surfaces up to two reviewed reminders, not permissions or completion decisions. It does not train a model or search chat archives.

## 導入 / Install

```sh
hermes plugins install kkwelfare/experience-recall --enable
```

新しいセッションで利用してください。日本語の依頼に対するヒントは単独で動作します。検証結果との連携には別途 [jev-route-screening](https://github.com/kkwelfare/jev-route-screening-public) の `request_goal_revision` が必要です。

Use a fresh session. The standalone `pre_llm_call` hook matches Japanese requests on Discord and Slack. The public build checks five reminders against bundled `docs/lessons.md` instead of an external wiki, and eight against local card digests. These are consistency checks, not signatures.

## Verification and optional feedback / 検証・任意評価

`transform_tool_result` adds `experience` only to a successful, matching revision result with evidence and unresolved parts. It does not monitor every final answer. After a new check with a method on a previously unresolved part, use `experience_evaluate` with the earlier `receipt`, the new `check_id`, `lesson` ID and `outcome`. Do not rate unknown effects. Receipts expire on restart, scope reset or cache eviction. Relevant hooks and stable host turn IDs are required; fallback uses private `approval.context` symbols that may change across Hermes versions.

同一セッション・利用者・目的版・成果物・候補分類の別版だけに評価を反映します。判断を変えた `changed` (+2)、候補内で提示が足りなかった `missing` (+1)、無関係な `irrelevant` (-1)、変化なし `no_effect` (0)。1版・教訓につき1回。未解決箇所の注意は順位が下がっても除外しません。評価は自己申告で、効果の実証ではありません。

## Privacy / 保存データ

No direct network calls. Advice and receipts enter the host's model context and may be logged by the host. Explicit ratings store hashed identifiers, an evidence reference hash, lesson ID and rating in `experience-recall/ratings.sqlite3` under the Hermes home. Hashes are pseudonymous, not anonymous. No raw messages or evidence text are stored by this plugin. Keep the database private.

会話や証拠の本文は本プラグインの評価DBに保存しません。評価DBは非公開で管理してください。ホスト側のログやモデル送信は別です。

## Tests

```sh
python3 -B -m unittest discover
```

Six standalone tests run and six integration tests skip without the optional dependency. For all twelve, use a trusted checkout of the linked repository (tested at `bb653f82529c86e840c457af88a00e978afcf8ea`):

```sh
JEV_SOURCE=/path/to/jev-route-screening-public python3 -B -m unittest discover
```

[MIT License](LICENSE) · Copyright (c) 2026 kkwelfare
