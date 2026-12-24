# ja-proofreading

textlint で日本語の Markdown を校正するスキル。実行時の手順は [SKILL.md](SKILL.md)。こちらは人間のメンテナ向けで、Claude は参照しない。

## 実行方法

- **`pnpm dlx` を使わない**: textlint はプリセットをカレントディレクトリの `node_modules` から探す。`pnpm dlx --package textlint --package textlint-rule-preset-ja-technical-writing` は展開先が不定で、`Failed to load packages` で失敗した（textlint 16.1.4、2026-12）。
- **使い捨てフォルダに `pnpm add`**: 対象リポジトリの外（OS の一時フォルダ）に置く。pnpm workspace の中（`temp/` を含む）で `pnpm add` すると、そのフォルダが workspace の一員になり、ルートの `pnpm-lock.yaml` が書き換わる。
- **`pnpm --dir <tl> exec textlint`**: カレントディレクトリが `<tl>` になるので `--rules-base-directory` が要らず、許可ルールも `Bash(pnpm --dir *)` の 1 本で `add` と `exec` を両方まかなえる。代わりに対象ファイルと設定は絶対パスで渡す。
- **`--fix` の終了コード**: 自動で直せない指摘が残っていても 0 を返す（ら抜き言葉を残したまま確認）。SKILL.md で再実行を必須にしているのはこのため。

## 規則の選定

プリセットは [textlint-rule-preset-ja-technical-writing](https://github.com/textlint-ja/textlint-rule-preset-ja-technical-writing)（v12.1.0）。技術文書向けで、このリポジトリのような技術ドキュメントに合う。

既定設定（[textlintrc.json](textlintrc.json)）で外した規則:

| 規則                               | 外した理由                                                   |
| ---------------------------------- | ------------------------------------------------------------ |
| `sentence-length`（100 字）        | 括弧の補足やパスを含む長めの文が多く、直すと文が細切れになる |
| `max-kanji-continuous-len`（6 字） | 「実装プラン概要」のような複合語で出る。誤りではない         |

`ja-no-mixed-period` は残し、`allowPeriodMarks` に `:`・`：` を足した。箇条書きの前置き（「次のとおり:」）が文末扱いで指摘されるため。プリセットの既定（`periodMark: "。"`）は規則の設定を丸ごと置き換えると消えるので、設定にも書き直している。`forceAppendPeriod` は既定で無効なので、`--fix` が句点を足すことはない。

残した規則のうち判断したもの（`maintenance/docs/repo-layout.md`・`README.md`・`maintenance/docs/device-setup.md` に当てて確認）:

- `max-ten`: 3 本とも指摘 0。残す。
- `no-doubled-joshi`: `repo-layout.md`（224 行）で 7 件。どれも「〜に〜に」「〜は〜は」の実際に読みにくい文だった。残す。自動修正はできないので、エージェントが読んで直すか、直さない理由を伝える。

入れなかったもの:

- `textlint-rule-preset-ja-spacing`: 半角英数字・インラインコード・リンクの前後に空白を求める。`repo-layout.md` だけで 500 件を超え、`README.md` も 300 件余り。空白を入れない書き方は誤りではなく文体の選択なので、既定には入れない。対象リポジトリが使っていれば、その設定ファイルに従う。

## 手元での確認

`<tl>` に textlint を入れ、適当な文書に当てる。誤りを混ぜた小さな Markdown（半角カナ・ら抜き言葉、同じ誤りをコードブロックと frontmatter にも入れる）を `temp/` に作ると、自動修正・手での修正・校正されない範囲をまとめて確かめられる。
