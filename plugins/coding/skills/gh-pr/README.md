# gh-pr

## フロントマター

- `allowed-tools` により、 `gh`・`git` コマンドおよびカスタムスクリプト（Python製）の使用を許可する
  - これにより、PRの詳細情報やCIチェック状態など、必要に応じて追加で情報を取得できるようにする

## スキルの説明

- PRの一覧取得は自動で実行する
  - ほぼ必ず実行する一覧取得コマンドを省略することで効率化
- コンテキストを大幅に消費しそうな内容は、自動埋め込みせずに、コマンドの実行を任せる
- PR詳細・レビューは同時に取得する需要があると考えてまとめて実行するためのカスタムスクリプトを用意
- Actions の失敗原因の調査は `skills/plugins/cicd/skills/diagnosing-actions` に任せる。このスキルの `pr-actions.py` は run の一覧・詳細・手動実行・追跡が主で、`failed` は軽い確認用

## 必要ツール

- Shellコマンドが使える環境
- GitHub CLI（`gh` コマンド）
- Gitコマンド（`git` コマンド）
- Python（スクリプトは標準ライブラリのみ。配布先に uv があるとは限らないので `python` で呼ぶ）

## 詳細メモ

### 対象リポジトリの決まり方

- `gh` は `GH_REPO`、`gh repo set-default` の設定、カレントディレクトリの git remote の順で対象を決める。サブモジュールの中では親ではなくサブモジュールのリポジトリになる
- `-R OWNER/REPO` は環境変数 `GH_REPO` に入れて `gh` に渡す。`gh repo view` だけは `GH_REPO` も `gh repo set-default` の設定も見ないので、`pr_common.py` の `repo_name_with_owner()`・`default_branch()` で個別に扱う
- `pr-create.py` は push 先がカレントの `origin` なので `-R` を持たない。`origin` が fork なら、宛先は `gh repo set-default` で決めてもらう。親リポジトリを自動で選ぶと、fork の中で PR を出している人の変更を外部に公開しかねないため
- `origin` と宛先は、改名や大文字小文字の違いで別物と誤らないよう、API が返す正規名で比べる
- PR の検索に `gh pr list --head` を使わないのは、ブランチ名だけで絞るので他人の fork の同名ブランチも拾うため

### 読み込み時のコマンド

- コマンドが失敗するとスキル自体が読み込めない。`pr-status.py` は、remote が無い・`gh` が無いなどの場合も理由を出して終了コード 0 で終わる
- 読み込み時のコマンドにコマンド置換 `$(...)` を書かない。通常の権限モードでは事前に検査できず、`allowed-tools` で許可していても読み込みが止まる
