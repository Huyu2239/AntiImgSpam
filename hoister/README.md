# hoister

Discord サーバー内で送信された画像を検知し、指定チャンネルへ転送して収集する Bot です。

## 動作

- 指定したギルド (`SOURCE_GUILD_ID`) 内のメッセージを監視
- 画像添付ファイルを検知して、指定チャンネル (`TARGET_CHANNEL_ID`) に再投稿
- 画像リンクの埋め込み (`embed.image`) もあわせて転送
- 転送時に送信元チャンネル、送信者、元メッセージへのリンクを付与

## 必要な権限

Bot には少なくとも次の権限が必要です。

- `View Channels`
- `Read Message History`
- `Send Messages`
- `Embed Links`
- `Attach Files`

また Developer Portal 側で `MESSAGE CONTENT INTENT` を有効化してください。

## セットアップ

1. 依存関係をインストール

```bash
pip install -e .
```

2. 環境変数を設定

```bash
cp .env.example .env
```

最低限、次の値を設定します。

- `DISCORD_TOKEN`: Bot トークン
- `SOURCE_GUILD_ID`: 監視対象サーバー ID
- `TARGET_CHANNEL_ID`: 転送先チャンネル ID

## 実行

```bash
hoister
```

または:

```bash
python -m hoister.bot
```

## 注意点

- Bot 自身や他 Bot の投稿は無視します。
- 添付画像が大きすぎて再投稿できない場合は、画像 URL のみ転送します。
- 埋め込み画像だけの投稿は、URL ベースで転送します。
