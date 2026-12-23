---
name: marp-deck
description: Use only when the user explicitly asks to make a slide deck or presentation (pptx, PDF or HTML slides) from Markdown with Marp, including パワーポイント・スライド・プレゼン資料の作成. Writes an outline (OUTLINE.md) first and waits for the user's OK, then writes slides.md and converts it. Do not propose or make a deck unasked.
# 前提: pnpm が必要。pptx・PDF・確認用 PNG は Chromium 系ブラウザ（Chrome / Edge）も要る。HTML はブラウザ不要
# marp-cli は pnpm dlx で都度実行し、グローバルインストールしない。Mermaid 図の SVG 化は writing-mermaid-diagrams の手順に任せる
# 同梱ファイル: outline-template.md（構成案の雛形）。設計意図は同階層の README.md（人間のメンテナ向け）
# コマンドは環境変数の前置・cd の連結を使わず、パスとフラグで書く（許可ルール pnpm dlx * に一致させるため）
allowed-tools: Bash(pnpm dlx *), PowerShell(pnpm dlx *)
meta:
  tag: []
  requires_repo_tools: none
  requires_env: none
  dependencies: none
  requires_install: pnpm, Chromium系ブラウザ
  requires_hooks: none
  needs_skills: writing-mermaid-diagrams
  requires_skills: writing-mermaid-diagrams
  status: experimental
  description: Marp で構成案から pptx・PDF・HTML のスライドを作る（第一版）
  version: 1.0.2
---

# Marp でスライド資料を作る

**2 段階で進める。構成案（OUTLINE.md）にユーザーの OK が出るまで、slides.md と変換結果は作らない。**

## 対象外

- 既存の pptx の編集。中身を読むだけなら doc-transcription スキル
- 依頼がない資料化。ユーザーが資料を明示的に頼んだときだけ使い、こちらから提案・作成しない

## 1. 置き場所を決める

元資料（資料の元ネタになる文書・フォルダ）の隣に `deliverables/<資料名>/` を作る。資料名は英小文字のケバブケース（例: `design-review`）。

- 元資料が会話や開いているファイルから特定できない場合だけ、置き場所をユーザーに聞く
- 同じ資料名のフォルダが既にあれば、上書きせず更新か別名かを確認する

最終的な構成:

```
deliverables/<資料名>/
  OUTLINE.md        # 構成案（ステップ 2）
  slides.md         # Marp ソース（ステップ 4）
  diagrams/*.mmd    # Mermaid 図のソース
  images/*.svg      # 図の変換結果
  <資料名>.pptx     # 完成品（形式は OUTLINE.md の output。.pdf / .html もある）
```

## 2. 構成案を書く（OUTLINE.md）

[outline-template.md](outline-template.md) をコピーして埋める。

- 元ネタは `source` に挙げたファイル。**書かれていない判断や数値を勝手に足さない**。足す場合は「追加提案」と明記する
- 聞き手・目的・時間・出力形式が依頼から読み取れなければ、テンプレートの値を仮置きし、確認事項に挙げる
- 出力形式（`output`）は次の表で選ぶ

  | `output` | 向く場面                              | 前提・制約                                                              |
  | -------- | ------------------------------------- | ----------------------------------------------------------------------- |
  | `pptx`   | PowerPoint で配る・発表者ノートを渡す | ブラウザが要る。各スライドは画像になり、PowerPoint でテキストを直せない |
  | `pdf`    | 配布・印刷                            | ブラウザが要る。ノートは `--pdf-notes` で PDF の注釈に入る              |
  | `html`   | ブラウザでそのまま発表する            | ブラウザ不要。画像は相対パスで参照するので、フォルダごと渡す            |

  PowerPoint でテキストを直せる pptx（marp-cli の `--pptx-editable`）は実験的で、このスキルでは扱わない。

- 1 スライド 1 メッセージ。目安は発表時間 1 分 ≒ 1 枚
- 各スライドに「図」欄を設け、使う Mermaid 図（元資料のどの図か、新規か）を書く
- frontmatter の `status` は `構成案`

書いたら、スライド一覧の要約と確認事項をユーザーに示し、**OK が出るまで止まる**。修正依頼があれば OUTLINE.md を直して再度確認する。

## 3. OK が出たら、いったん止まる

OUTLINE.md の `status` を `OK` にする。以降、構成を変えたくなったら先に OUTLINE.md を直してユーザーに確認する。

**`status: OK` にしたら、必ずそこで止まり、「このまま slides.md と変換に進むか」をユーザーに聞く。** 返事を待たずにステップ 4 に進まない。

- ユーザーはここでセッションを分け、別のエージェントに構成案を見せて質問・修正することがある
- 続ける場合はステップ 4 へ。別セッションで再開する場合のために、OUTLINE.md のパスを伝えておく

### 別セッションで再開するとき

- 既存の `deliverables/<資料名>/OUTLINE.md` の `status` を見て、どこから再開するかを決める
  - `構成案`: ステップ 2 の確認から
  - `OK`: OUTLINE.md 以外に会話の前提がないので、まず OUTLINE.md と `source` のファイルを読み、ステップ 4 から進める
  - `作成済み`: 修正依頼への対応として扱う
- 前のセッション以降に OUTLINE.md が手で直されている可能性があるので、記憶ではなくファイルの内容に従う

## 4. Marp ソースを書く（slides.md）

```markdown
---
marp: true
theme: default
paginate: true
size: 16:9
title: <資料タイトル>
---

<!-- _class: lead -->
<!-- _paginate: false -->

# <資料タイトル>

<サブタイトル / 日付>

---

## <スライドタイトル>

- 箇条書きは 3〜5 行まで

![w:900](images/01-overview.svg)

<!--
発表者ノート: 話す内容をここに書く（pptx のノートになる）
-->
```

- スライド区切りは `---`。OUTLINE.md のスライド番号と順番を一致させる
- 発表者ノートは HTML コメントで書く（OUTLINE.md の「話すこと」を移す）
- 文字が溢れそうなら、スライドを分けるか削る
- **Mermaid は Marp で描画されない**。図ごとに `diagrams/<番号>-<名前>.mmd` を書き、writing-mermaid-diagrams スキルの「mermaid-cli で描画・検証する」の手順で `images/<番号>-<名前>.svg` にして、画像として貼る
  - 元資料の Mermaid を流用してよいが、スライド用にノードを減らして簡略化する（横長の `flowchart LR` が収まりやすい）

## 5. 変換して確認する

コマンドはリポジトリのどこから実行してもよい。画像のパスは slides.md の場所から解決されるので `cd` は要らない。`<dir>` は `deliverables/<資料名>` へのパス。

```bash
# 確認用 PNG（全スライド。slide.001.png, slide.002.png … が出る）
pnpm dlx @marp-team/marp-cli <dir>/slides.md --no-stdin --images png --allow-local-files -o <dir>/temp-preview/slide.png
# 完成品（OUTLINE.md の output に合わせて 1 つ）
pnpm dlx @marp-team/marp-cli <dir>/slides.md --no-stdin --pptx --allow-local-files -o <dir>/<資料名>.pptx
pnpm dlx @marp-team/marp-cli <dir>/slides.md --no-stdin --pdf --allow-local-files -o <dir>/<資料名>.pdf
pnpm dlx @marp-team/marp-cli <dir>/slides.md --no-stdin -o <dir>/<資料名>.html
```

- `--no-stdin` は必ず付ける。標準入力が端末でないと marp-cli は標準入力からの Markdown を待ち、エージェントの Bash ツールでは何も出さずに止まる
- `--allow-local-files` が無いと、ブラウザを使う変換（PNG・pptx・PDF）でローカルの SVG が抜ける。信頼できない slides.md には付けない
- ブラウザは Chrome → Edge → Firefox の順に自動で探す。見つからないと言われたら `--browser-path <実行ファイル>` を足す

  | 環境    | `--browser-path` の例                                                                          |
  | ------- | ---------------------------------------------------------------------------------------------- |
  | Linux   | `/usr/bin/google-chrome`、`/usr/bin/chromium`                                                  |
  | WSL     | Linux 側の Chrome、または `"/mnt/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"` |
  | Windows | `"C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"`                               |
  | macOS   | `"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"`                               |

  シェルで `BROWSER_PATH` を常設しているなら不要。コマンドの前に `VAR=… ` を付ける書き方は許可ルールに一致しないので使わない

- PNG を Read で目視し、文字の溢れ・図の潰れ・日本語の表示を確認して直す。確認後 `temp-preview/` は削除する
- pptx を渡すときは「各スライドは画像なので PowerPoint では文字を直せない。直すなら slides.md を直して再変換する」とユーザーに伝える
- OUTLINE.md の `status` を `作成済み` にし、完成品のパスをユーザーに伝える

## 修正依頼への対応

- 文言・図の修正: slides.md / diagrams を直して再変換
- 構成（枚数・順番・主張）や出力形式の変更: OUTLINE.md を直して確認を取ってから slides.md に反映
