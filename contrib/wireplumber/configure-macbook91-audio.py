"""Configure the MacBook9,1 four-channel PCM and jack labels in WirePlumber 0.4."""

import re
from pathlib import Path

if Path("/sys/class/dmi/id/product_name").read_text().strip() != "MacBook9,1":
    raise SystemExit("This audio profile requires MacBook9,1")

config_dir = Path.home() / ".config/wireplumber"
profile_dir = config_dir / "macbook91"
profile_dir.mkdir(parents=True, exist_ok=True)
rule_dir = config_dir / "main.lua.d"
rule_dir.mkdir(exist_ok=True)

stock = Path("/usr/share/alsa-card-profile/mixer/profile-sets/default.conf").read_text()
sections = re.split(r"(?m)(?=^\[)", stock)
stereo = next(section for section in sections if section.startswith("[Mapping analog-stereo]"))
stereo = re.sub(r"(?m)^device-strings\s*=.*$", "device-strings = hw:%f", stereo)
hdmi = [section for section in sections if section.startswith("[Mapping hdmi-")]
profile = profile_dir / "profile.conf"
output_paths = []
for output, icon, plugged, unplugged in (
    ("speaker", "audio-speakers", "no", "yes"),
    ("headphones", "audio-headphones", "yes", "no"),
):
    output_path = profile_dir / f"macbook91-{output}.conf"
    output_path.write_text(
        "[General]\n"
        "priority = 100\n"
        f"description-key = analog-output-{output}\n\n"
        "[Properties]\n"
        f"device.icon_name = {icon}\n\n"
        "[Jack Headphone]\n"
        f"state.plugged = {plugged}\n"
        f"state.unplugged = {unplugged}\n"
    )
    # ACP adds the .conf suffix when it loads each path.
    output_paths.append(str(output_path.with_suffix("")))

profile.write_text(
    "[General]\nauto-profiles = yes\n\n"
    "[Mapping analog-surround-40]\n"
    "description = Built-in Speakers and Headphones\n"
    "device-strings = hw:%f\n"
    "channel-map = front-left,front-right,rear-left,rear-right\n"
    f"paths-output = {' '.join(output_paths)}\n"
    "priority = 100\n"
    "direction = output\n\n"
    + stereo + "\n" + "\n".join(hdmi)
)
(rule_dir / "52-macbook91-cs4208.lua").write_text(f"""
table.insert(alsa_monitor.rules, {{
  matches = {{{{ {{ "device.name", "equals", "alsa_card.pci-0000_00_1f.3" }} }}}},
  apply_properties = {{
    ["api.alsa.use-ucm"] = false,
    ["api.alsa.soft-mixer"] = true,
    ["device.profile-set"] = "{profile}",
    ["api.acp.auto-profile"] = false,
    ["api.acp.auto-port"] = false,
  }},
}})
table.insert(alsa_monitor.rules, {{
  matches = {{{{ {{ "node.name", "matches", "alsa_output.pci-0000_00_1f.3.analog-surround-40*" }} }}}},
  apply_properties = {{
    ["channelmix.upmix"] = true,
    ["channelmix.upmix-method"] = "simple",
  }},
}})
""".lstrip())
