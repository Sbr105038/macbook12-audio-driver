/* SPDX-License-Identifier: GPL-2.0-or-later */

#define MACBOOK91_SPEAKER_DAC	0x0a
#define MACBOOK91_SPEAKER_PIN	0x1d
#define MACBOOK91_HP_DAC		0x02
#define MACBOOK91_HP_PIN		0x10

static void macbook91_clear_dac(struct hda_codec *codec, hda_nid_t nid)
{
	__snd_hda_codec_cleanup_stream(codec, nid, 1);
	/* The Apple verb sequence can assign a tag outside the HDA cache. */
	snd_hda_codec_write(codec, nid, 0, AC_VERB_SET_CHANNEL_STREAMID, 0);
}

static void macbook91_resync_capture(struct hda_codec *codec)
{
	struct cs_spec *spec = codec->spec;
	struct hda_gen_spec *gen = &spec->gen;

	if (!gen->dyn_adc_switch || !gen->cur_adc)
		return;

	__snd_hda_codec_cleanup_stream(codec, gen->cur_adc, 1);
	snd_hda_codec_setup_stream(codec, gen->cur_adc, gen->cur_adc_stream_tag,
				   0, gen->cur_adc_format);
}

static void macbook91_capture_hook(struct hda_pcm_stream *hinfo,
				   struct hda_codec *codec,
				   struct snd_pcm_substream *substream,
				   int action)
{
	if (action == HDA_GEN_PCM_ACT_PREPARE)
		macbook91_resync_capture(codec);
}

/* PCM prepare/cleanup and unsolicited jack changes share prepare_mutex. */
static void macbook91_route_playback(struct hda_codec *codec, bool headphone)
{
	struct cs_spec *spec = codec->spec;
	unsigned int format = spec->macbook91_format;
	hda_nid_t nid = headphone ? MACBOOK91_HP_DAC : MACBOOK91_SPEAKER_DAC;

	spec->macbook91_headphone = headphone;
	if (headphone)
		headphones_a1534(codec);
	else
		play_a1534(codec);

	/* Replay programs a fixed tag and format. Rebind to the real stream. */
	macbook91_clear_dac(codec, MACBOOK91_HP_DAC);
	macbook91_clear_dac(codec, MACBOOK91_SPEAKER_DAC);
	snd_hda_codec_write(codec, MACBOOK91_SPEAKER_PIN, 0,
			    AC_VERB_SET_PIN_WIDGET_CONTROL, headphone ? 0 : PIN_OUT);

	if (spec->macbook91_stream_tag) {
		snd_hda_codec_write(codec, nid, 0, AC_VERB_SET_POWER_STATE,
				    AC_PWRST_D0);
		if (headphone) {
			/* The stereo DAC consumes the first two of the four slots. */
			format = (format & ~AC_FMT_CHAN_MASK) | 1;
		} else {
			/* The TDM channel count is separate from the format word. */
			snd_hda_codec_write(codec, nid, 0, AC_VERB_SET_CVT_CHAN_COUNT,
					    format & AC_FMT_CHAN_MASK);
		}
		snd_hda_codec_setup_stream(codec, nid, spec->macbook91_stream_tag, 0,
					   format);
	}

	/* Jack replay can reset the internal microphone's ADC stream. */
	macbook91_resync_capture(codec);
}

static int macbook91_playback_prepare(struct hda_pcm_stream *hinfo,
				      struct hda_codec *codec,
				      unsigned int stream_tag, unsigned int format,
				      struct snd_pcm_substream *substream)
{
	struct cs_spec *spec = codec->spec;

	spec->macbook91_stream_tag = stream_tag;
	spec->macbook91_format = format;
	macbook91_route_playback(codec, snd_hda_jack_detect(codec, MACBOOK91_HP_PIN));
	return 0;
}

static int macbook91_playback_cleanup(struct hda_pcm_stream *hinfo,
				      struct hda_codec *codec,
				      struct snd_pcm_substream *substream)
{
	struct cs_spec *spec = codec->spec;

	spec->macbook91_stream_tag = 0;
	macbook91_clear_dac(codec, MACBOOK91_HP_DAC);
	macbook91_clear_dac(codec, MACBOOK91_SPEAKER_DAC);
	return 0;
}

static void macbook91_jack_callback(struct hda_codec *codec,
				    struct hda_jack_callback *cb)
{
	struct cs_spec *spec = codec->spec;
	bool headphone;

	snd_hda_power_up_pm(codec);
	mutex_lock(&codec->bus->prepare_mutex);
	headphone = snd_hda_jack_detect(codec, MACBOOK91_HP_PIN);
	if (spec->macbook91_headphone != headphone)
		macbook91_route_playback(codec, headphone);
	mutex_unlock(&codec->bus->prepare_mutex);
	snd_hda_power_down_pm(codec);
}

static int macbook91_build_pcms(struct hda_codec *codec)
{
	struct cs_spec *spec = codec->spec;
	struct hda_pcm_stream *playback;
	int err;

	err = cs_4208_build_pcms_explicit(codec);
	if (err < 0)
		return err;

	playback = &spec->gen.pcm_rec[0]->stream[SNDRV_PCM_STREAM_PLAYBACK];
	playback->nid = MACBOOK91_SPEAKER_DAC;
	/* Four 16-bit slots at 44.1 kHz are required by the TDM amplifiers. */
	playback->channels_min = 4;
	playback->ops.open = NULL;
	playback->ops.prepare = macbook91_playback_prepare;
	playback->ops.cleanup = macbook91_playback_cleanup;
	spec->gen.pcm_capture_hook = macbook91_capture_hook;
	return 0;
}

static int macbook91_init(struct hda_codec *codec)
{
	struct hda_jack_callback *cb;
	int err = cs_init(codec);

	if (err < 0)
		return err;

	/* Release the trace's tag until this codec has a prepared PCM. */
	snd_hda_codec_write(codec, MACBOOK91_SPEAKER_DAC, 0,
			    AC_VERB_SET_CHANNEL_STREAMID, 0);
	snd_hda_codec_write(codec, MACBOOK91_HP_DAC, 0,
			    AC_VERB_SET_CHANNEL_STREAMID, 0);
	cb = snd_hda_jack_detect_enable_callback(codec, MACBOOK91_HP_PIN,
						 macbook91_jack_callback);
	if (IS_ERR(cb))
		codec_warn(codec, "MacBook9,1: headphone jack callback: %ld\n", PTR_ERR(cb));
	return 0;
}

static int macbook91_resume(struct hda_codec *codec)
{
	int err;

	if (codec->core.dev.power.power_state.event != PM_EVENT_ON) {
		setup_a1534(codec);
		play_a1534(codec);
	}
	err = macbook91_init(codec);
	if (err < 0)
		return err;
	snd_hda_regmap_sync(codec);
	return 0;
}

static const struct hda_codec_ops macbook91_patch_ops = {
	.build_controls = cs_4208_build_controls_explicit,
	.build_pcms = macbook91_build_pcms,
	.init = macbook91_init,
	.free = snd_hda_gen_free,
	.unsol_event = snd_hda_jack_unsol_event,
	.stream_pm = snd_hda_gen_stream_pm,
	.resume = macbook91_resume,
};
