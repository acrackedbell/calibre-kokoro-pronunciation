import json
import os
import re
import urllib.request
from calibre.customize import InterfaceActionBase

def _get_prefs():
    from calibre_plugins.kokoro_pronunciations.config import prefs, DEFAULT_DICT_PATH
    return prefs, DEFAULT_DICT_PATH

def _resolve_kokoro_voice_name(voice_path):
    vstr = str(voice_path)
    stem = os.path.splitext(os.path.basename(vstr))[0]
    if re.match(r"^[a-z]{2}_[a-z0-9_]+$", stem):
        return stem
    try:
        from calibre.utils.tts.kokoro import kokoro_metadata
        meta = kokoro_metadata()
        voices = meta.get("voices", meta) if isinstance(meta, dict) else {}
        for name, vdata in voices.items():
            sha = getattr(vdata, "sha256", "") or (vdata.get("sha256", "") if isinstance(vdata, dict) else "")
            if sha and (sha[:12] in vstr or (stem and sha.startswith(stem))):
                return name
    except Exception as e:
        print("KokoroPronunciations metadata lookup warning:", e, flush=True)
    return "af_heart"

def _apply_kokoro_patch():
    try:
        from calibre.utils.tts import kokoro, piper

        # 1. Local dictionary hook (active whenever running locally or as fallback)
        if not getattr(kokoro.Lexicon.__init__, "_is_custom_patched", False):
            orig_lex_init = kokoro.Lexicon.__init__

            def custom_lex_init(self, golds, silvers, british):
                if not british:
                    prefs, default_path = _get_prefs()
                    prefs.refresh()
                    raw_path = prefs["dict_path"].strip() or default_path
                    dict_path = os.path.expanduser(os.path.expandvars(raw_path))
                    if os.path.exists(dict_path):
                        try:
                            with open(dict_path, "r", encoding="utf-8-sig") as f:
                                custom = json.load(f)
                            golds = dict(golds)
                            for k, v in custom.items():
                                golds[k] = v
                                golds[k.lower()] = v
                                golds[k.capitalize()] = v
                        except Exception as e:
                            print(f"KokoroPronunciations dict error ({dict_path}):", e)
                return orig_lex_init(self, golds, silvers, british)

            custom_lex_init._is_custom_patched = True
            kokoro.Lexicon.__init__ = custom_lex_init
            kokoro.load_lexicon.cache_clear()

        # 2. Remote GPU dispatch hook inside Piper worker thread
        if not getattr(piper.Piper._synthesize, "_is_remote_patched", False):
            orig_set_kokoro = piper.Piper.set_kokoro_voice
            orig_set_voice = piper.Piper.set_voice
            orig_synth = piper.Piper._synthesize

            def custom_set_kokoro(self, result_callback, voice, rate=0, sentence_delay=0.2, as_16bit_samples=True):
                self._remote_cb = result_callback
                self._remote_voice_path = voice.voice_path
                self._remote_speed = float(kokoro.speed_from_rate(rate))
                self._remote_as_16bit = as_16bit_samples
                return orig_set_kokoro(self, result_callback, voice, rate, sentence_delay, as_16bit_samples)

            def custom_set_voice(self, *args, **kwargs):
                self._remote_voice_path = None
                return orig_set_voice(self, *args, **kwargs)

            def custom_synth(self, voice_id, utterance_id, text):
                prefs, _ = _get_prefs()
                prefs.refresh()
                host = prefs["host"].strip()
                vpath = getattr(self, "_remote_voice_path", None)
                cb = getattr(self, "_remote_cb", None)
                as_16bit = getattr(self, "_remote_as_16bit", True)

                if prefs["enabled"] and host and vpath and cb and as_16bit and text.strip():
                    voice_name = _resolve_kokoro_voice_name(vpath)
                    port = prefs["port"]
                    timeout = prefs["timeout"]
                    remote_url = f"http://{host}:{port}/v1/audio/speech"

                    try:
                        payload = json.dumps({
                            "model": "kokoro",
                            "input": text,
                            "voice": voice_name,
                            "speed": getattr(self, "_remote_speed", 1.0),
                            "response_format": "pcm",
                        }).encode("utf-8")
                        req = urllib.request.Request(
                            remote_url,
                            data=payload,
                            headers={"Content-Type": "application/json"},
                        )
                        with urllib.request.urlopen(req, timeout=timeout) as resp:
                            pcm = resp.read()
                        if pcm:
                            cb(
                                piper.SynthesisResult(
                                    utterance_id=utterance_id,
                                    bytes_per_sample=2,
                                    audio_data=pcm,
                                    num_samples=len(pcm) // 2,
                                    sample_rate=24000,
                                    is_last=True,
                                ),
                                None,
                                None,
                            )
                            return
                    except Exception as e:
                        print(f"Kokoro remote fallback to local CPU ({e})", flush=True)

                return orig_synth(self, voice_id, utterance_id, text)

            custom_synth._is_remote_patched = True
            piper.Piper.set_kokoro_voice = custom_set_kokoro
            piper.Piper.set_voice = custom_set_voice
            piper.Piper._synthesize = custom_synth

    except Exception as e:
        print("KokoroPronunciations patch error:", e)

_apply_kokoro_patch()

class KokoroPronunciationsPlugin(InterfaceActionBase):
    name = "Kokoro Pronunciations"
    description = "Custom Kokoro TTS pronunciations with optional remote GPU server offload"
    supported_platforms = ["linux", "osx", "windows"]
    author = "George Bell"
    version = (1, 4, 1)
    minimum_calibre_version = (9, 0, 0)
    actual_plugin = "calibre_plugins.kokoro_pronunciations.ui:KokoroPronunciationsAction"

    def initialize(self):
        _apply_kokoro_patch()

    def is_customizable(self):
        return True

    def config_widget(self):
        from calibre_plugins.kokoro_pronunciations.config import ConfigWidget
        return ConfigWidget()

    def save_settings(self, config_widget):
        config_widget.save_settings()
