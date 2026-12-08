# Linux audio for the 12-inch MacBook

[日本語](README.ja.md)

This is a DKMS driver for the Cirrus Logic CS4208 codec in the 12-inch MacBook.
If you have an Early 2016 MacBook with silent speakers or trouble switching to
wired headphones, start with the [Zorin OS 18 setup guide](docs/macbook91-zorin18.md).
It covers installation, upgrading from the old DKMS package, and rollback.

## Early 2016 MacBook

Check your model and kernel before following the guide.

```sh
cat /sys/class/dmi/id/product_name
uname -r
```

| | Tested setup |
| --- | --- |
| MacBook | 12-inch Retina, Early 2016 (`MacBook9,1`, CS4208 `106b:6500`) |
| Linux | Zorin OS 18 Pro, `6.14.0-33-generic` |
| Audio | PipeWire 1.0.5, WirePlumber 0.4.17 |

On this setup, both the built-in speakers and wired headphones play left and
right stereo. Plugging or unplugging the jack changes the output during
playback and updates the label under **Settings → Sound**. The installed DKMS
module also loaded after reboot.

The **4.0** profile supplies the four digital slots that drive the internal
speakers. PipeWire maps stereo into that stream, and the headphone DAC uses the
first two slots.

Other kernels, WirePlumber 0.5, deep sleep, and headset microphones still
need testing with this setup.

## 2017 MacBook and other setups

For `MacBook10,1` (2017), see the upstream build and install instructions. For
an Ubuntu HWE kernel, use the matching kernel headers and Ubuntu source.
[Upstream instructions](https://github.com/leifliddy/macbook12-audio-driver#installation) · [Ubuntu HWE build notes](docs/ubuntu-hwe.md)

Software-volume examples are available for [WirePlumber 0.4](contrib/wireplumber/main.lua.d/51-macbook-cs4208-softvol.lua)
and [WirePlumber 0.5](contrib/wireplumber/wireplumber.conf.d/51-macbook-cs4208-softvol.conf).

## Credits

Based on leifliddy's MacBook driver and davidjo's original MacBook Pro work.
The 2016 fix also drew on the upstream hardware reports and Weegee's
MacBook9,1 research. [Sources and provenance](docs/macbook91-zorin18.md#provenance) · [License](COPYING)
