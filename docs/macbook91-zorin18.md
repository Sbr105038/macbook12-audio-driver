# MacBook9,1 audio on Zorin OS 18

This guide covers the 12-inch Retina MacBook (Early 2016), model `MacBook9,1`,
with the Cirrus Logic CS4208 codec and subsystem ID `106b:6500`. The
configuration was tested on Zorin OS 18 Pro with Ubuntu HWE kernel
`6.14.0-33-generic` (package `6.14.0-33.33~24.04.1`), PipeWire 1.0.5, and
WirePlumber 0.4.17.

The hardware test covered left and right playback on the internal speakers and
wired headphones, automatic switching in both directions during playback,
corresponding output labels in Sound Settings, and driver loading after reboot.
Other kernel releases, WirePlumber 0.5, deep suspend/resume, and headset microphone
input are outside the tested configuration.

## Build and install the tested DKMS version

Boot `6.14.0-33-generic` on the MacBook, then get the matching Ubuntu headers and
the build tools.

```bash
sudo apt install git dkms build-essential curl patch python3 linux-headers-6.14.0-33-generic
git clone https://github.com/Sbr105038/macbook12-audio-driver.git
cd macbook12-audio-driver
```

Build the dedicated `0.1.macbook91.1` package for the verified kernel. An
existing source directory for this version is reused when it has the same
contents. The HWE preparation script retrieves the corresponding Ubuntu source
and verifies its archives before building.

```bash
(
    set -eu
    kernel=6.14.0-33-generic
    module=macbook12-audio-driver
    version=0.1.macbook91.1
    destination="/usr/src/$module-$version"

    test "$(cat /sys/class/dmi/id/product_name)" = MacBook9,1
    test "$(uname -r)" = "$kernel"
    test "$(dpkg-query -W -f='${Version}' "linux-headers-$kernel")" = '6.14.0-33.33~24.04.1'

    staging=$(mktemp -d)
    trap 'rm -rf -- "$staging"' EXIT
    cp -R Makefile_cirrus Makefile_cs420x patch_cirrus \
        prepare.cirrus.driver.sh prepare.ubuntu-hwe.py "$staging/"
    sed 's/^PACKAGE_VERSION="0\.1"$/PACKAGE_VERSION="0.1.macbook91.1"/' \
        dkms.conf > "$staging/dkms.conf"
    printf '%s\n' 'BUILD_EXCLUSIVE_KERNEL="^6[.]14[.]0-33-generic$"' >> "$staging/dkms.conf"

    if [ -d "$destination" ]; then
        sudo diff -qr "$staging" "$destination"
    else
        sudo cp -R "$staging" "$destination"
    fi
    sudo dkms build -m "$module" -v "$version" -k "$kernel"
)
```

After the build succeeds, run `dkms status`. If it lists `macbook12-audio-driver/0.1`
as installed for `6.14.0-33-generic`, uninstall that version for this kernel.
Its DKMS sources remain available for rollback.

```bash
sudo dkms uninstall -m macbook12-audio-driver -v 0.1 -k 6.14.0-33-generic
```

Install the new build. If installation fails after uninstalling `0.1`, use the
rollback commands below before rebooting.

```bash
sudo dkms install -m macbook12-audio-driver -v 0.1.macbook91.1 -k 6.14.0-33-generic
```

## Set up the sound profile

Confirm `wireplumber --version` reports 0.4.x. Run the generator as the desktop
user. It writes the four-channel PCM mapping, software volume policy, and two
jack-dependent output labels under `~/.config/wireplumber/`.

```bash
python3 contrib/wireplumber/configure-macbook91-audio.py
```

Reboot into the same Zorin kernel. Select the profile once from the desktop
user's terminal.

```bash
pactl set-card-profile alsa_card.pci-0000_00_1f.3 output:analog-surround-40+input:analog-stereo
pactl set-default-sink alsa_output.pci-0000_00_1f.3.analog-surround-40
```

Verify that the module on disk and the loaded module have the same `srcversion`,
then play a stereo track while plugging and unplugging the jack. Look for
**Headphones** and **Speakers** under **Settings → Sound → Output Device**.

```bash
dkms status -m macbook12-audio-driver -v 0.1.macbook91.1
modinfo -F srcversion snd_hda_codec_cirrus
cat /sys/module/snd_hda_codec_cirrus/srcversion
pactl get-default-sink
```

The internal amplifiers receive four TDM slots at 44.1 kHz. PipeWire maps the
application's stereo stream to those slots. The headphone DAC uses the first
two slots. The kernel reroutes the active stream when the jack changes, and
WirePlumber exposes the corresponding label on the same playback device.

## Roll back

Use `dkms status` to check the installed versions. If the dedicated version is
installed, uninstall it for the tested kernel. If you previously used the `0.1`
package, reinstall it for that kernel.

```bash
sudo dkms uninstall -m macbook12-audio-driver -v 0.1.macbook91.1 -k 6.14.0-33-generic
sudo dkms install -m macbook12-audio-driver -v 0.1 -k 6.14.0-33-generic
```

If you ran the profile generator, move its rule aside or restore your previous
copy of that rule, then reboot into the same kernel.

```bash
mv ~/.config/wireplumber/main.lua.d/52-macbook91-cs4208.lua ~/.config/wireplumber/macbook91/52-macbook91-cs4208.lua.disabled
```

## Provenance

The driver extends leifliddy's `macbook12-audio-driver` at commit `bd8bf06`,
including its Ubuntu HWE source preparation. The model-specific codec routing
and the WirePlumber profiles are additions in this fork. The kernel codec
sources retain their GPL notices and the license text is in [COPYING](../COPYING).
[Upstream driver](https://github.com/leifliddy/macbook12-audio-driver)

Reports in upstream issue #72 and Weegee's MacBook9,1 project informed the
speaker converter and TDM routing analysis.
[Upstream hardware reports](https://github.com/leifliddy/macbook12-audio-driver/issues/72)
[MacBook9,1 audio research](https://github.com/Weegee/macbook91-cs4208-pub)
