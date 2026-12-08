# MacBook9,1 の音声ドライバー 0.2.macbook91.1

12インチ Retina MacBook（Early 2016、`MacBook9,1`）と
Zorin OS 18 Pro の Ubuntu HWE `7.0.0-44-generic`
（`7.0.0-44.44~24.04.1`）向けです。WirePlumber 0.4 の音声プロファイルを使用します。

標準の Ubuntu ソースに CS4208 `106b:6500` の処理を追加しています。
内蔵スピーカーには DAC `0x0a` から 44.1 kHz、16 ビット、4 チャンネルを送り、
ヘッドホンには DAC `0x02` を使います。再生とジャックの切り替え時に内蔵マイクの
ADC ストリームを維持する処理を引き継ぎ、コーデックごとの状態で動作するようにしています。

実機では、通常再起動後に `snd_hda_codec_cs420x` の DKMS 版が読み込まれ、
左右のスピーカーテストを再生し、内蔵マイクが音を拾うことを確認しました。
有線イヤホンの抜き差し、スリープ復帰、ほかのカーネル版はこのリリースで未検証です。

## インストール

対応するヘッダーとビルドツールを用意し、GitHub リリースの `.tar.gz` を展開します。
以下は展開したフォルダーの端末で実行します。作業中のカーネルからも、指定した 7.0 向けにビルドできます。

```bash
sudo apt install dkms build-essential linux-headers-7.0.0-44-generic
sha256sum -c SHA256SUMS
```

```bash
(
    set -eu
    kernel=7.0.0-44-generic
    module=macbook12-audio-driver
    version=0.2.macbook91.1
    tree="$module-$version"
    destination="/usr/src/$tree"

    test "$(cat /sys/class/dmi/id/product_name)" = MacBook9,1
    test "$(dpkg-query -W -f='${Version}' "linux-headers-$kernel")" = '7.0.0-44.44~24.04.1'
    sha256sum -c --quiet SHA256SUMS

    if [ -d "$destination" ]; then
        sudo diff -qr "$tree" "$destination"
    else
        stage=$(sudo mktemp -d /usr/src/.macbook91-dkms.XXXXXX)
        trap 'sudo rm -rf -- "$stage"' EXIT
        sudo cp -R -- "$tree/." "$stage/"
        sudo chmod 0755 "$stage"
        sudo mv -T -- "$stage" "$destination"
    fi
    sudo dkms install -m "$module" -v "$version" -k "$kernel"
    sudo update-initramfs -u -k "$kernel"
)
```

WirePlumber 0.4 を使用し、MacBook9,1 用のプロファイルが未設定の場合は、
デスクトップのユーザーとして次を実行します。

```bash
python3 configure-macbook91-audio.py
```

通常再起動して 7.0.0-44 を選び、ログイン後に出力とモジュールを確認します。

```bash
uname -r
modinfo -n snd_hda_codec_cs420x
cat /sys/module/snd_hda_codec_cs420x/srcversion
pactl get-default-sink
```

出力先の設定が必要なら、次のコマンドで 4 チャンネル出力を選びます。

```bash
pactl set-card-profile alsa_card.pci-0000_00_1f.3 output:analog-surround-40+input:analog-stereo
pactl set-default-sink alsa_output.pci-0000_00_1f.3.analog-surround-40
```

## 切り戻し

この版を対象カーネルから外し、起動イメージを再生成してから通常再起動します。

```bash
sudo dkms uninstall -m macbook12-audio-driver -v 0.2.macbook91.1 -k 7.0.0-44-generic
sudo update-initramfs -u -k 7.0.0-44-generic
```

## 配布ソースの再作成

リポジトリ直下で実行します。Ubuntu の公式ソースを取得し、固定した
ソース記述ファイルの SHA-256 と Ubuntu の配布チェックサムを照合してから、
実機でビルドした版と同じコーデックソースをパッケージにまとめます。

```bash
python3 releases/zorin-hwe-7.0.0-44/package.py macbook91-cs4208-zorin-hwe-7.0.0-44-v0.2.macbook91.1.tar.gz
```

元のコードは leifliddy/macbook12-audio-driver と Ubuntu の HWE ソースに基づきます。
6.14 で検証した音声構成は [以前のガイド](https://github.com/Sbr105038/macbook12-audio-driver/blob/27fc7c2094751d904fc59bd52a0f20b5975520e9/docs/macbook91-zorin18.md) にあります。
