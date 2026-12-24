---
# 同梱ファイル: renderer-differences.md（表示環境ごとの差異）/ readability-techniques.md（見やすさ・メンテしやすさのテクニック）
# 2026-12 に topics プラグインから doc-tools プラグインへ移動（文書の「描く」担当）。Mermaid固有の他スキルはなし
# writing-skill-webの判断（静的スナップショット vs 動的検索/取得）: mermaid.js.orgはllms.txt/llms-full.txtを公開していない
# （https://mermaid.js.org/llms.txt・llms-full.txt とも2026-08-10時点で404）ため静的スナップショットの型は使わず、
# 動的検索/取得パターンを採用（web-lookup/tav-cliへ委譲。WEB検索クライアントを自前実装しない）
# requires_env(TAVILY_API_KEY)はweb-lookup/tav-cli経由の任意依存。未設定でも本文の静的な記述だけで大半は足りる
# 前提（手順4の描画・構文検証だけ）: pnpm と Chromium 系ブラウザ。mermaid-cli は pnpm dlx で都度実行し、グローバルインストールしない
# ブラウザは環境変数でなく -p の JSON（executablePath）で渡す。許可ルール pnpm dlx * に一致させるため、前置代入・cd の連結はしない
# WSL から Windows 側の Edge は mermaid-cli では起動できない（2026-12 確認）。WSL では Linux 側に Chrome/Chromium を入れる
# marp-deck スキルはスライドに貼る図の SVG 化をこの手順4に任せている
name: writing-mermaid-diagrams
allowed-tools: Bash(pnpm dlx *), PowerShell(pnpm dlx *)
description: Use when writing or editing Mermaid diagrams (flowchart, sequence, class, state, ER, etc.) in Markdown files, SKILL.md docs, PR descriptions, or Claude Artifacts, or rendering them to SVG/PNG or checking their syntax with mermaid-cli. Covers two failure modes that plain Mermaid knowledge misses — diagrams that render differently (or break) across VS Code preview / Mermaid Live Editor / GitHub / Claude Artifacts, and diagrams that are technically valid but hard to read (crossing edges, unlabeled arrows, oversized graphs) or hard to maintain (unstable node IDs, no comments).
meta:
  tag: []
  requires_repo_tools: none
  requires_env: TAVILY_API_KEY
  dependencies: none
  requires_install: pnpm, Chromium系ブラウザ
  requires_hooks: none
  requires_skills: web-lookup, tav-cli
  status: experimental
  description: no description
  version: 1.2.1
# このスキル自身はMermaid公式ドキュメントのミラーを持たない。理由と仕組みは次の通り。

# - `mermaid.js.org`は`llms.txt`/`llms-full.txt`（AI向けの索引・全文ダンプ）を公開していない（2026-08-10時点で両方404）。そのため`langchain-docs`/`openrouter-docs`スキルが使う「ダウンロードスクリプト同梱＋freshnessチェック」の型（静的スナップショットパターン、詳細は`writing-skill-web`スキル参照）は使わない。
---

# Mermaid図の作成

Mermaid記法自体は知っていても、「どこで見るか」で結果が変わることと、「文法的に正しい」ことと「読みやすい」ことは別問題である点を見落としがち。このスキルはその2点を補う。

## 手順

1. **図を描く前に、どのレンダラーで見られるかを決める** — VS Codeのプレビューだけで見るのか、GitHubのPR/README上で見るのか、Mermaid Live Editorで作って別の場所に貼るのか、Claude Artifactsに埋め込むのか。複数のレンダラーで見られるなら、その全部を洗い出したうえで手順2へ進む。
2. **複数のレンダラーをまたぐ場合、または挙動が怪しい場合は [renderer-differences.md](renderer-differences.md) を読む** — VS Code / Mermaid Live Editor / GitHub / Claude Artifactsの間でバージョン差・セキュリティレベル差により見え方が変わる具体的なポイントをまとめている。1つのレンダラーでしか見られない単純な図なら読み飛ばしてよい。
   - **このファイルはスナップショットであり、自動更新されない。** バージョン番号・拡張機能名など「変わりうる事実」の記述を鵜呑みにせず疑わしいと感じたら、手順3の要領で`tav-cli`（`tav search`）に再確認させる。
3. **図を書く（または直す）**
   - [readability-techniques.md](readability-techniques.md) の技法（方向の選び方、エッジの間引き、subgraphの使い方、ノードID設計、ラベル付け、コメント）を当てはめる
   - 文法自体が不安、または最新の構文・変更点を確認したい場合は、**学習データの記憶だけで書かず**、公式Diagram Syntaxリファレンス(`https://mermaid.js.org/intro/syntax-reference.html`)を`web-lookup`スキル(`page`)で取得する（既知の1URLの本文取得はこのスキルが適任。`mermaid.js.org`はllms.txt/llms-full.txtを公開していないため、このスキル自体は静的スナップショットを同梱せず、都度`web-lookup`/`tav-cli`に頼る）
   - 特定の図の種類（`sequenceDiagram`, `classDiagram`, `erDiagram`等）の詳しい構文や、直近のMermaidリリースでの変更点を横断的に調べたい場合は`tav-cli`（`tav search`/`tav search-extract`、`mermaid.js.org`へのドメイン絞り込みを推奨）を使う
4. **実際にレンダリングして確認する** — 文法エラーが出ないことと、意図通りの見た目（交差なし・読める文字サイズ）になっていることは別。少なくとも1つのレンダラー（VS Codeのプレビュー、または[mermaid.live](https://mermaid.live)）で目視確認する。複数のレンダラーで見られる図なら、手順1で洗い出したレンダラーそれぞれで確認する。
   - **SVG/PNG に描画する・構文を機械的に検証する**ときは mermaid-cli を使う（後述「mermaid-cli で描画・検証する」）。スライドや画像しか貼れない場所に載せる図、README 用の図の検証に使う。
5. **大きすぎる/複雑すぎると感じたら、無理に1枚に収めず分割する** — 詳細は[readability-techniques.md](readability-techniques.md)の分割の節。

## mermaid-cli で描画・検証する

図は `.mmd` ファイル（Mermaid のソースだけ。` ```mermaid ` の囲みは付けない）に書き、`pnpm dlx` で都度実行する。入出力はパスで渡すので、どのフォルダからでも動く。

```bash
pnpm dlx @mermaid-js/mermaid-cli -p <puppeteer.json> -b white -i diagrams/01-overview.mmd -o images/01-overview.svg
```

- 出力形式は `-o` の拡張子で決まる（`.svg` / `.png` / `.pdf`）。PNG を Read で目視するなら `.png`、スライドや文書に貼るなら劣化しない `.svg`
- `-b white` は背景色。省くと透明になり、暗い背景の上で読めなくなる
- **ブラウザが要る**。指定しないと `Could not find chrome-headless-shell` で失敗する（同梱ブラウザはダウンロードされない）。`-p` に次の JSON を渡して、手元のブラウザを指定する。JSON は図のフォルダか一時フォルダに作る（コミットしない）

  ```json
  { "executablePath": "/usr/bin/google-chrome" }
  ```

  | OS                    | `executablePath` の例                                                    |
  | --------------------- | ------------------------------------------------------------------------ |
  | Linux・WSL            | `/usr/bin/google-chrome`、`/usr/bin/chromium`（`command -v` で確かめる） |
  | Windows（PowerShell） | `C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe`           |
  | macOS                 | `/Applications/Google Chrome.app/Contents/MacOS/Google Chrome`           |
  - **WSL から Windows 側の Edge（`/mnt/c/...msedge.exe`）は起動できない**（`Failed to launch the browser process`）。WSL では Linux 側に Chrome か Chromium を入れる
  - root 実行やサンドボックスの使えない環境（コンテナなど）では、JSON に `"args": ["--no-sandbox"]` を足す
  - シェルで `PUPPETEER_EXECUTABLE_PATH` を常設しているなら `-p` は要らない。コマンドの前に `VAR=… ` を付ける書き方は、許可ルール `Bash(pnpm dlx *)` に一致しないので使わない

- **構文検証**: 検証だけのオプションは無いので、描画して終了コードを見る。構文エラーなら `Parse error on line N: …` を出して終了コード 1 になり、出力ファイルは作られない。エラーの行番号は `.mmd` の行番号

## 最新情報の取得（このスキルが「陳腐化」しないための仕組み）

- 構文・最新挙動を確認したくなったその場で`web-lookup`（1URL）/`tav-cli`（キーワード検索・複数URL）に取得を委譲する（動的検索/取得パターン）。このスキルはWEB検索クライアントを自前実装しない。
- [renderer-differences.md](renderer-differences.md)自体は執筆時点（2026-08-10）のスナップショットとして残す。これは「調べ直す起点」であって「常に正しい最終真実」ではない。VS Codeのバージョン・拡張機能の統合状況など変わりやすい記述を見つけたら、`tav-cli`（`tav search "VS Code mermaid markdown preview 20XX"`のような形）で現在の状態を再確認し、大きく変わっていたら本ファイルを更新する。

## このスキルの対象外

- **Claude ArtifactsのHTML内で、Mermaidではなく手描きのinline SVGで図を描く場合** — inline SVGの技法（`viewBox`・`currentColor`でのテーマ対応・`<marker>`等）は扱わない。何を描くべきか・矢印にラベルを付ける等の設計原則は[readability-techniques.md](readability-techniques.md)がそのまま参考になる。
- **棒グラフ・折れ線グラフなど数値データの可視化** — Mermaidの`pie`/`xychart-beta`程度の単純なものはこのスキルの範囲内だが、本格的なデータビジュアライゼーションは`dataviz`スキルの領分。
