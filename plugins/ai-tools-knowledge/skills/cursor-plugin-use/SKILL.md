---
name: cursor-plugin-use
description: Use when installing, creating, managing, or distributing plugins for Cursor, now the Agents Window of Grok Build — plugin structure, the `.cursor-plugin/plugin.json` manifest, the Agent Plugins open standard (root `plugin.json`), bundled components (rules, skills, agents, commands, MCP servers, hooks), local testing from `~/.cursor/plugins/local`, publishing to the Cursor Marketplace, team and Enterprise marketplaces, plugin installation modes, and managing installed plugins from Customize. Not for Agent Skills authoring details (use cursor-skill-use) or general Cursor features (use cursor-docs).
meta:
  tag: []
  requires_repo_tools: none
  requires_env: none
  dependencies: none
  requires_install: none
  requires_hooks: none
  requires_skills: cursor-docs, cursor-skill-use
  status: experimental
  description: no description
  version: 1.0.3
---

# Cursor プラグインの使い方

Grok Build（旧 Cursor）の Agents Window のプラグインを**使う・作る・配布する・管理する**ためのスキル。プラグインは rules・skills・agents・commands・MCP servers・hooks を配布可能なバンドルにまとめる仕組みで、Customize 画面や Cursor Marketplace からインストール・管理する。

プラグインに同梱されるスキルの `SKILL.md` の書き方詳細は **cursor-skill-useスキル**、Cursor全般の最新公式情報は **cursor-docsスキル** を使う。このスキルはスナップショットベースで陳腐化しうるため、最新情報はそちらを優先する。新しい端末版の `grok` は別の製品で、ローカルのプラグインも `.grok/plugins/`・`~/.grok/plugins/` から読む。

## 公式ドキュメントを先に確認する

実装、レビュー、デバッグの開始時に、必ず最新の公式情報を確認する。マニフェストの完全スキーマ、コンポーネント形式、提出チェックリストは公式の Plugins reference が一次情報である。

1. **cursor-docsスキル** を使い、`docs.grok.com/build/agents-window` の Plugins ページおよび Plugins reference ページの最新本文を取得する。
2. 公式ページの取得に失敗した場合は失敗を明示し、本スキルが依拠するスナップショット（2026-12-28 取得、[../cursor-skill-use/references/plugins.md](../cursor-skill-use/references/plugins.md)）を使う。取得失敗時は変動しうる点（マニフェストの省略可能フィールド、ディレクトリ名、URL 等）を断定しない。
3. ローカルの記憶や古いサンプルだけで、マニフェストフィールド、コンポーネントの既定ディレクトリ、インストール手順を決めない。

## プラグインの構成要素

プラグインの形式は 2 つあり、マニフェストの場所で見分けられる。どちらも同じ手順でインストールでき、チームマーケットプレースにも混在できる。

| 形式                                                       | マニフェスト                                     | 入れられるもの                                     |
| ---------------------------------------------------------- | ------------------------------------------------ | -------------------------------------------------- |
| Grok Build Plugins（旧 Cursor プラグイン）                 | `.cursor-plugin/plugin.json`                     | 下の表のすべてと `variables`                       |
| [Agent Plugins](https://agent-plugins.org)（オープン標準） | ルートの `plugin.json`（`$schema` で標準を示す） | Skills と MCP Servers だけ。ほかのツールでも使える |

Agent Plugins の `${PLUGIN_ROOT}`・`${PLUGIN_DATA}` は `mcp.json` で展開されない。プラグインのルートには `${CURSOR_PLUGIN_ROOT}` を使う。以下は Grok Build Plugins の説明。

プラグインは以下のコンポーネントを任意の組合せでバンドルできる。

| コンポーネント  | 説明                                                  |
| --------------- | ----------------------------------------------------- |
| **Rules**       | 恒久的なAIの指針・コーディング規約（`.mdc` ファイル） |
| **Skills**      | 複雑なタスク向けの特殊なエージェント能力              |
| **Agents**      | カスタムエージェント設定とプロンプト                  |
| **Commands**    | エージェント実行可能なコマンドファイル                |
| **MCP Servers** | Model Context Protocol 連携                           |
| **Hooks**       | イベント駆動の自動化スクリプト                        |

プラグインは **canvases**（共有セットアップテンプレート）を同梱することもできる（例: Hex Canvas・Atlassian Canvas）。インストール済みプラグインから Customize で開き、ゼロから設定せずに開始できる。

## プラグインの構造とマニフェスト

プラグインは `.cursor-plugin/plugin.json` マニフェストを持つディレクトリ。コンポーネントは既定ディレクトリから自動発見される。公式テンプレート（`github.com/cursor/plugin-template`）から始めるか、ゼロから作る。

```text
my-plugin/
├── .cursor-plugin/
│   └── plugin.json
├── rules/
│   └── coding-standards.mdc
├── skills/
│   └── code-reviewer/
│       └── SKILL.md
└── mcp.json
```

マニフェストで必須なのは `name` のみ。`description`・`version`・`author.name` は省略可能。コンポーネントは既定ディレクトリから自動発見されるが、マニフェストでカスタムパスを指定することもできる（完全スキーマは公式 Plugins reference を確認すること）。カスタムパスを書いたコンポーネントでは、既定ディレクトリは走査されない。

```json
{
  "name": "my-plugin",
  "description": "Custom development tools",
  "version": "1.0.0",
  "author": { "name": "Your Name" }
}
```

## プラグインのインストール

プラグインはマーケットプレースからインストールし、プロジェクトスコープまたはユーザーレベルで使える。

- **公式マーケットプレース**: [cursor.com/marketplace](https://cursor.com/marketplace) で公式プラグインを発見・インストール。プラグインは Git リポジトリとして配布され、一つ一つ手動レビューを経て掲載される。
- **コミュニティ**: コミュニティプラグインや MCP サーバーは [cursor.directory](https://cursor.directory) を参照。
- **Customize**: サイドバーの Customize からキーワード検索でインストールできる。
- **MCP Apps deeplinks**: MCP サーバー設定をインストールリンクで共有できる（`cursor://anysphere.cursor-deeplink/mcp/install?...` 形式。詳細は公式 MCP install links ドキュメント）。

## プラグインの作成

1. `.cursor-plugin/plugin.json` マニフェスト（必須は `name` のみ）を持つディレクトリを作る。
2. バンドルしたいコンポーネント（rules・skills・agents・commands・hooks・MCP サーバー）を既定ディレクトリに配置する。
3. コンポーネントは既定ディレクトリから自動発見される。既定以外の場所に置きたい場合はマニフェストでカスタムパスを指定する（詳細は公式 Plugins reference）。

スキルの `SKILL.md` の書き方（frontmatter の `name`/`description`/`paths`/`disable-model-invocation`、発見場所、スコーピング）は **cursor-skill-useスキル** を参照。プラグインに同梱するスキルも同じ仕様に従う。

## ローカルテスト

公開前に `~/.cursor/plugins/local` から読み込ませる。

1. プラグイン用フォルダを作る: `~/.cursor/plugins/local/my-plugin`
2. プラグインファイルをコピーし、`.cursor-plugin/plugin.json` がプラグインルートにあることを確認する。
3. Cursor を再起動、または **Developer: Reload Window** を実行する。
4. Customize でルール・スキル・MCP サーバー等の読み込みを確認する。

- シンボリックリンクは、リンク先が `~/.cursor/plugins/local` の中のフォルダのときだけ読まれる。別の場所にあるリポジトリへのリンクは読み飛ばされるので、コピーする。
- 同じ名前のマーケットプレース版も入っていると、エディタと旧 CLI では両方が読まれる。試す間は片方を消すか名前を変える。
- Enterprise では、管理者が **Allow local plugin imports** を有効にしないと読まれない（既定は無効）。

## 公開

準備ができたら [cursor.com/marketplace/publish](https://cursor.com/marketplace/publish) から審査に提出する。全プラグインがオープンソース必須・手動レビュー対象で、更新時も掲載前にレビューされる。

マルチプラグインリポジトリの場合は `.cursor-plugin/marketplace.json` を置く。完全なマニフェストスキーマ・コンポーネント形式・提出チェックリストは公式 Plugins reference を参照。

## チーム・エンタープライズマーケットプレース

チームマーケットプレースは Teams および Enterprise プランで利用可能（Teams: 最大1つ、Enterprise: 無制限）。**Dashboard → Plugins & MCPs** で管理する（Enterprise では管理者のみ追加可能）。Teams の上限に、次の Default マーケットプレースは数えない。

### Default チームマーケットプレース

**Default** チームマーケットプレースは共有プラグインと MCP サーバーを Cursor 全体で連携する。管理者は Cloud Agents で利用可能な Team MCP サーバーを追加し、同じサーバーをチームメイトが Agents Window・IDE・端末版でインストール・設定できるようにできる。ただし Default マーケットプレースに追加しても全開発者に自動インストール・有効化されるわけではない（管理者がマーケットプレースのアクセスとインストールモードを制御し、各開発者は MCP プロバイダで認証が必要な場合がある）。

### 既存 Team MCP の移行

管理者はスタンドアロンの Team MCP サーバーを Default マーケットプレースへリンクできる: **Dashboard → Plugins & MCPs** の **Team servers** でサーバーの **Add to** を開き、**Team marketplace** を選ぶ。マーケットプレースからリンクした MCP プラグインを削除、またはマーケットプレースを削除すると Team MCP サーバーが削除されることがある（確認メッセージを確認してから続行する）。

### マーケットプレースのアクセス制御

チームマーケットプレースは既定でチーム全員が利用可能。**Marketplace Settings → Marketplace Access** で選択した Organization Group に制限できる（チームのメンバーかつ選択グループ所属のユーザーのみアクセス、チーム管理者は常にアクセスを保持）。Organization Group のメンバーシップは SCIM で IdP から同期できる。

### プラグインのインストールモード

対象オーディエンスごとに配布方式を選ぶ。

- **Default Off**: 開発者がプラグインを見つけて自分でインストールするか選べる。
- **Default On**: 既定でインストールされるが、開発者はオプトアウトできる。
- **Required**: 常にインストールされ、アンインストール不可。

### チームマーケットプレースの追加

**Dashboard → Plugins & MCPs → Team marketplaces → New marketplace** で、**Create here**（ゼロから作成）か **Import from a repository** を選ぶ。GitHub・GitLab・Bitbucket・Azure DevOps の URL を受け付ける。その後 **Manage marketplace** の **Add plugins from a repository** でプラグインを追加・レビューし、アクセスと Auto Refresh を設定する。

### 個人のスキルをチームに公開する

Teams・Enterprise では、`~/.cursor/skills/` のスキルを **Customize → Skills** の **Publish** で Default マーケットプレースに公開できる。スキルはプラグインに包まれ、手元の `~/.cursor/skills/` からプラグインのフォルダへ移る。ほかのメンバーには自動では入らない。

### プラグインの最新保持

GitHub からインポートした場合、初回インポート時にプラグインがインデックスされる。更新方法は2つ。

- **自動**: Enable Auto Refresh をオンにすると、マーケットプレースが追跡するブランチに push があるたび自動更新される（[Cursor GitHub App](https://docs.grok.com/build/agents-window/integrations/github.md) のインストールが必要。最大10分に1回再インデックスされ、連続 push は最新コミットにバッチ化される）。
- **手動**: "Refresh" をクリックする。

リポジトリごとインポートしたマーケットプレースでは、Auto Refresh がマニフェスト全体を読み直し、新しく足したプラグインも拾う。プラグインを個別に足したマーケットプレースでは既存のものしか更新されないので、新しいプラグインはリポジトリ URL を再インポートして足す。

## インストール済みプラグインの管理

サイドバーの **Customize** を開き、プラグイン・MCP サーバー・ルール・スキルを1ページで管理する。user・workspace・team スコープでフィルタし、何がインストールされているか確認できる。

- **MCP サーバー**: Customize で各サーバーのトグルを on/off する。無効化したサーバーは読み込まれず、チャットにも現れない。
- **Rules と Skills**: Customize で管理する。ルールは Always / Agent Decides / Manual を切り替えられる。スキルは Agent Decides セクションに現れ、チャットで `/skill-name` で手動呼び出しもできる。

### workspaceOpen フックでの動的プラグイン読み込み

`workspaceOpen` フックがプラグインパスを返すと、ワークスペースを開いたときにそのプラグインを読み込める。読み込むプラグインセットがワークスペース自身に依存する場合に有用（詳細は公式 Hooks リファレンス）。

## デバッグと検証

1. プラグインが Customize に表示されない場合は、`.cursor-plugin/plugin.json` がプラグインルートにあるか、`name` フィールドがあるか、配置場所（`~/.cursor/plugins/local/<name>/`）を確認し、**Developer: Reload Window** で再読み込みする。
2. ローカルテストでは、変更のたびに `~/.cursor/plugins/local/<name>/` へコピーし直し、各コンポーネント（ルール・スキル・MCP サーバー）が期待通り読み込まれるか Customize で個別に確認する。
3. スキルが認識されない場合は `name` とフォルダ名の一致・配置場所を確認する（詳細は cursor-skill-useスキル）。
4. MCP サーバーが動かない場合は OAuth 必要な local MCP の前提（Cursor アプリでの事前認証）や、cloud と local で `headers`/`auth`/`env` の到達先の違いを確認する（詳細は cursor-docs / 公式 MCP ドキュメント）。
5. 公開前に、テンプレートリポジトリの構成と自分のプラグイン構成を見比べ、コンポーネントが既定ディレクトリ（またはマニフェストのカスタムパス）に置かれているか確認する。

## 関連ドキュメント

- [Plugins](https://docs.grok.com/build/agents-window/plugins.md) — プラグインの使い方・作り方・マーケットプレース（本スキルのスナップショット一次情報）
- [Plugins reference](https://docs.grok.com/build/agents-window/reference/plugins.md) — マニフェスト完全スキーマ・コンポーネント形式・提出チェックリスト
- [Marketplace security](https://docs.grok.com/build/agents-window/help/security-and-privacy/marketplace-security.md) — プラグインのレビュー・セキュリティ
- [MCP install links](https://docs.grok.com/build/agents-window/mcp/install-links.md) — MCP サーバー設定の共有リンク
- [Cursor Marketplace](https://cursor.com/marketplace) — 公式プラグインの発見・インストール
- [cursor.directory](https://cursor.directory) — コミュニティプラグイン・MCP サーバー
- [plugin template repository](https://github.com/cursor/plugin-template) — 公式プラグインテンプレート
- スキルの `SKILL.md` の書き方・発見場所・フロントマターは **cursor-skill-useスキル**、Cursor全般の最新公式情報は **cursor-docsスキル** を使う
