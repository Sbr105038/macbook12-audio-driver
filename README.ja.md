# 12インチMacBookのLinux用オーディオドライバー

[English](README.md)

12インチMacBookのCirrus Logic CS4208向けDKMSドライバーです。2016年型で
内蔵スピーカーが鳴らない、有線イヤホンへの切り替えがうまくいかない場合は、
[Zorin OS 18の導入手順](docs/macbook91-zorin18.md)から始めてください。
旧DKMS版からの更新と元に戻す手順も載せています。

## 2016年型MacBook

導入前に機種IDとカーネルを確認します。

```sh
cat /sys/class/dmi/id/product_name
uname -r
```

| | 実機で確認した構成 |
| --- | --- |
| MacBook | 12インチ Retina Early 2016（`MacBook9,1`、CS4208 `106b:6500`） |
| Linux | Zorin OS 18 Pro、`6.14.0-33-generic` |
| 音声 | PipeWire 1.0.5、WirePlumber 0.4.17 |

内蔵スピーカーと有線イヤホンの両方で、左右のステレオ再生を確認しました。
再生中にイヤホンを抜き差しすると、実際の出力先に合わせて「設定 → サウンド」の
表示も切り替わります。DKMSで導入したドライバーの再起動後の読み込みも確認済みです。

サウンド設定の「4.0」は、内蔵スピーカーのアンプに送る4枠のデジタル信号に
合わせたプロファイルです。PipeWireがステレオ音源を4枠に割り当て、イヤホンには
先頭2枠から左右を出力します。

ほかのカーネル、WirePlumber 0.5、深いスリープからの復帰、
ヘッドセットのマイクは未検証です。

## 2017年型とほかの構成

`MacBook10,1`（2017年型）のビルドと導入は上流の手順を参照してください。
Ubuntu HWEカーネルでは、カーネルに対応するヘッダーとUbuntuのソースを使います。
[上流の導入手順](https://github.com/leifliddy/macbook12-audio-driver#installation) · [Ubuntu HWEのビルド詳細](docs/ubuntu-hwe.md)

ソフトウェア音量の設定例は [WirePlumber 0.4用](contrib/wireplumber/main.lua.d/51-macbook-cs4208-softvol.lua) と
[WirePlumber 0.5用](contrib/wireplumber/wireplumber.conf.d/51-macbook-cs4208-softvol.conf) を置いています。

## 参考にしたプロジェクト

leifliddyのMacBook用ドライバーと、davidjoのMacBook Pro向けの成果がベースです。
2016年型の修正では、上流の実機報告とWeegeeのMacBook9,1向けの調査を参考にしました。
[出典と来歴](docs/macbook91-zorin18.md#provenance) · [ライセンス](COPYING)
