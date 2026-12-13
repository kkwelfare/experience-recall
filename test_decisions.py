import unittest
from recall import before_turn,recall,ADVICE,EXTRA


class Decisions(unittest.TestCase):
    def test_examples(self):
        tests = {'読み上げの音が途切れた':'voice','腕が動き続ける':'sequence','ログインが切れてる？':'live','元の版のまま一部を修正':'scope','公開版に切り替えて動作確認して':'live', 'ポーズはやめておこう。動きを修正':'retired',
                 '同じ入力エラーが繰り返される':'loop','Jevの低確信で停止した':'advisor',
                 'イラストの絵柄が違うので描き直して':'image','前の版に戻して再開して':'scope',
                 '口パクが不自然':'mouth','イントネーションがおかしい':'voice',
                 '記事の引用元と原文を確認して':'source','次は3つとも校正かけて':'coverage',
                 'スライドの文字の重なりを直して':'layout','表情が一瞬変わっている':'sequence',
                 '絵柄はそのままで背景を修正':'intent'}
        self.assertEqual(set(ADVICE),set(tests.values()))
        for text,expected in tests.items():
            with self.subTest(text=text):
                self.assertEqual(recall(text)[0],expected)
                self.assertLessEqual(len(recall(text)),2)

    def test_no_injection(self):
        for platform in ('discord','slack'):
            for msg in ['[kanban] Task completed 動画の一部を修正', '[user] [kanban] 動画の一部を修正',
                        '[IMPORTANT: Background process] 原稿の一部を直して','[user] 再開して',
                        '人物の動きについてどういう意味はある？', 'Slackの通知だけ修正',
                        '進めて','[user] OK\n\n{"request_goal": "動画の一部を直して"}']:
                self.assertIsNone(before_turn(platform=platform,session_id='a',turn_id='b',sender_id='c',user_message=msg))
