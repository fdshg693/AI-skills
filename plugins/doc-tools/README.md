# doc-tools

文書を「読む / 描く / 見せる / 整える」ための Claude Code プラグイン。

| 責務   | スキル                                                       | 入力                                  | 出力                                         | 前提                                                                |
| ------ | ------------------------------------------------------------ | ------------------------------------- | -------------------------------------------- | ------------------------------------------------------------------- |
| 読む   | [doc-transcription](skills/doc-transcription/)               | ローカルの `.pdf`・`.pptx` 1 つ       | `temp/doc-transcription/` の Markdown        | uv                                                                  |
| 描く   | [writing-mermaid-diagrams](skills/writing-mermaid-diagrams/) | Mermaid 図（Markdown・PR 本文等）     | 図の記述。必要なら SVG・PNG と構文検証       | 描画・検証だけ pnpm と Chromium 系ブラウザ                          |
| 見せる | [marp-deck](skills/marp-deck/)                               | 元資料・題材                          | `OUTLINE.md` → `slides.md` → pptx・PDF・HTML | pnpm。pptx・PDF・確認用 PNG は Chromium 系ブラウザも（HTML は不要） |
| 整える | [ja-proofreading](skills/ja-proofreading/)                   | 指定された日本語の Markdown・テキスト | 校正済みの文書（自動修正は差分を見せてから） | pnpm（textlint を使い捨てフォルダに入れる）                         |

- doc-transcription は抽出スクリプトと `uv.lock` を同梱しており、対応する CLI を `tools/` からインストールしなくても、スキルをよそへ移して動く（旧 `my-tools-no-install` のうち文書処理の部分）。
- 外部 CLI（marp-cli・mermaid-cli・textlint）はグローバルに入れず、pnpm で都度実行する。
- marp-deck はスライドに貼る Mermaid 図の SVG 化を writing-mermaid-diagrams に任せる。

一覧は生成カタログ [skills/CATALOG.md](skills/CATALOG.md)。スキルの置き方は [web-lookup](../web-lookup/README.md) と同じ。
