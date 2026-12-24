---
name: ja-proofreading
description: Proofreads Japanese Markdown or plain-text documents with textlint (preset-ja-technical-writing), auto-fixes what textlint can fix after showing the diff, and fixes the rest by reading each message. Use when the user asks to proofread or lint specific Japanese documents, including 日本語の校正・文章校正・表記揺れのチェック・textlint. Only the documents the user names; never the whole repository.
# 前提: pnpm が必要。textlint は対象リポジトリの外の使い捨てフォルダに pnpm add して使う（pnpm dlx ではプリセットを読めない）
# 対象リポジトリの中で pnpm add しない（pnpm workspace だとルートの lockfile が書き換わる）
# 同梱ファイル: textlintrc.json（既定の規則セット）。規則の選定理由は同階層の README.md（人間のメンテナ向け）
# コマンドは環境変数の前置・cd の連結を使わず、pnpm --dir と絶対パスで書く（許可ルールに一致させるため）
allowed-tools: Bash(mkdir -p *), Bash(pnpm --dir *), PowerShell(pnpm --dir *)
meta:
  tag: []
  requires_repo_tools: none
  requires_env: none
  dependencies: textlint, textlint-rule-preset-ja-technical-writing
  requires_install: pnpm
  requires_hooks: none
  requires_skills: none
  status: experimental
  description: textlint で日本語の Markdown を校正する（第一版）
  version: 1.0.1
---

# textlint で日本語の文書を校正する

## 対象

- ユーザーが名前を挙げた Markdown（`.md`）とプレーンテキスト（`.txt`）の文書だけ。**リポジトリ全体やフォルダ全体に当てない**（既存文書に大量の指摘が出て、依頼と関係ない差分になる）
- frontmatter とコードブロックの中は校正されない（textlint の Markdown 解析がそうなっている。設定は要らない）

対象外: 英語の文書、文体規約そのものの見直し、textlint を lefthook や CI に組み込むこと。

## 1. textlint を用意する

対象リポジトリの**外**の使い捨てフォルダに入れる。`<tl>` はそのフォルダの絶対パス。

| 環境              | `<tl>` の例                                                         |
| ----------------- | ------------------------------------------------------------------- |
| Linux・WSL・macOS | `/tmp/ja-proofreading-textlint`                                     |
| Windows           | `C:/Users/<ユーザー名>/AppData/Local/Temp/ja-proofreading-textlint` |

```bash
mkdir -p <tl>
pnpm --dir <tl> add textlint textlint-rule-preset-ja-technical-writing
```

- `<tl>/node_modules/.bin/textlint` が既にあれば、入れ直さず使う
- 対象リポジトリに設定ファイルがあり、そこにプリセット以外の規則（`textlint-rule-` で始まるパッケージ）が書かれていれば、同じ `pnpm --dir <tl> add` で足す

## 2. 設定を選ぶ

対象リポジトリのルートに `.textlintrc`・`.textlintrc.json`・`.textlintrc.yml` などがあればそれを使う。無ければ同梱の [textlintrc.json](textlintrc.json) を使う。対象リポジトリに設定ファイルを作らない。

`<config>` は選んだ設定の絶対パス。同梱のものは、この SKILL.md があるディレクトリの絶対パスに `textlintrc.json` を付けたもの。

## 3. 指摘を出す

`pnpm --dir` はカレントディレクトリを `<tl>` に変えるので、**対象ファイルと設定は絶対パスで渡す**。

```bash
pnpm --dir <tl> exec textlint --config <config> <対象の絶対パス> ...
```

- 終了コード 0 は指摘なし、1 は指摘あり。件数が多いときは `-f json` を足して規則ごとに数える
- 行番号:列番号、メッセージ、規則名（`ja-technical-writing/...`）が出る。`✓` の付いた指摘は自動修正できる

## 4. 自動修正できる指摘を直す

対象ファイルが git で追跡されていて、修正後に `git diff` で差分を見せられるときだけ行う。そうでなければ、差分の表示だけにしてユーザーに確認する。

```bash
pnpm --dir <tl> exec textlint --config <config> --fix --dry-run --format diff <対象の絶対パス>
pnpm --dir <tl> exec textlint --config <config> --fix <対象の絶対パス>
```

1 行目で差分を確かめてから 2 行目を実行する。直るのは半角カナ・ら抜き以外の誤用・冗長な表現・句点の混在などの一部。

**`--fix` は自動で直せない指摘が残っていても終了コード 0 を返す。** 直したあとは必ずステップ 3 を再実行して残りを確かめる。

## 5. 残った指摘を読んで直す

文体（ですます調・である調）の混在、ら抜き言葉、同じ助詞の連続（`no-doubled-joshi`）、読点の多さ（`max-ten`）などは、Edit で文を書き換えて直す。

- 意味を変えない。言い換えで文意が変わりそうなら、直さずにユーザーへ指摘として伝える
- 固有名詞・引用・コマンド名・UI の文言のように、規則に合わせると誤りになる箇所は直さない。直さなかった指摘は、行番号と理由をまとめて伝える
- 直したら、ステップ 3 を再実行して指摘が減ったことを確かめる

## 報告

直した件数（自動修正・手で直した数）と、直さずに残した指摘とその理由を伝える。
