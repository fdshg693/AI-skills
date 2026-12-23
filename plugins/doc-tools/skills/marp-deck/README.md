# marp-deck

Markdown（Marp）からスライド資料を作るスキル。実行時の手順は [SKILL.md](SKILL.md)。こちらは人間のメンテナ向けで、Claude は参照しない。

## なぜ 2 段階か

構成（枚数・順番・主張）の誤りは、slides.md を書いて変換してから気付くと直しが大きい。先に OUTLINE.md で構成だけ合意し、`status: OK` で一度止める。止めるのは、ユーザーがセッションを分けて別のエージェントに構成案を見せることがあるため。OUTLINE.md の `status`（`構成案` / `OK` / `作成済み`）は、別セッションでの再開位置を決める唯一の手がかりなので、会話の記憶より優先させる。

## 出力形式

- **pptx**: marp-cli の通常の pptx は、各スライドをブラウザで描画した画像を貼ったもの。見た目は崩れないが PowerPoint でテキストを直せない。発表者ノートは pptx のノートに入る。
- **PDF**: ノートは `--pdf-notes` で注釈に入る。
- **HTML**: ブラウザ不要で変換できる。画像は相対パスで参照するので、フォルダごと渡す。
- **編集できる pptx**（`--pptx-editable`）: 扱わない。LibreOffice Impress が要り、複雑なテーマで崩れ、発表者ノートに対応せず、再現性が通常の pptx より低い（marp-cli v4.5.1 の README）。WSL で動作も確かめていない。

## `--no-stdin`

marp-cli は標準入力が端末でないと、標準入力から Markdown を読もうとする。Claude Code の Bash ツールでは標準入力が閉じないため、ファイルを渡しても何も出さずに止まった（2026-12、v4.5.1、WSL）。全コマンドに `--no-stdin` を付ける。

## ブラウザの渡し方

ブラウザは marp-cli の自動探索（chrome → edge → firefox）に任せ、見つからないときだけ `--browser-path` を付ける。Windows の絶対パスを書いた設定ファイルは同梱しない（WSL・Linux で動かない）。環境変数（`BROWSER_PATH`）をコマンドの前に付ける書き方は、Claude Code の許可ルール `Bash(pnpm dlx *)` に一致しないので本文では使わない。

WSL2 の既定（NAT ネットワーク）では、marp-cli は Windows 側の Edge を自動では探さない。`--browser-path` で `/mnt/c/...msedge.exe` を渡せば PDF まで変換できる。一方 mermaid-cli は Windows 側の Edge を起動できないので、図の SVG 化には Linux 側の Chrome が要る（writing-mermaid-diagrams 側に書いてある）。

## 取り込み元からの変更

別リポジトリで使っていたスキルを一般化して取り込んだ（2026-12）。元リポジトリのフォルダ構造（題材フォルダ、練習の回答の昇格）、Windows の Edge のパスを書いた `puppeteer.json`、「anthropic-skills:pptx より優先する」の記述は外した。Mermaid の SVG 化の手順は writing-mermaid-diagrams に移し、ここからは参照だけにした。

## 手元での確認

小さな OUTLINE.md と slides.md を `temp/` に作り、SKILL.md のステップ 5 のコマンドで PNG・pptx・PDF・HTML を出して確かめる。`temp/` は gitignore 済み。
