# Calibre Kokoro TTS custom pronunciations and remote server support plugin

## Files

- `KokoroPronunciations.zip` — Calibre plugin with GUI settings, dynamic voice hash resolution, remote GPU dispatch, and local dictionary fallback.
- `kokoro_pronunciations.json` — Local fallback dictionary for Calibre offline/CPU mode.
- *Remote:*: `proxy.py`, `pronunciations.json`, and `docker-compose.yml`

---

## Install
1. Create Plugin Zip from sources
```bash
cd Plugin
zip -q ../KokoroPronunciations.zip __init__.py config.py ui.py plugin-import-name-kokoro_pronunciations.txt
cd ..
```
2. Install plugin and copy pronunciations to config dir (example)
```bash
calibre-customize -a KokoroPronunciations.zip
mkdir -p ~/.config/calibre
cp kokoro_pronunciations.json ~/.config/calibre/
```

3. Remote Server (optional)
- Copy proxy.py, pronunciations.json, and docker-compose.yaml to e.g. c:\kokoro
```Powershell
cd c:\kokoro
docker compose up -d
```

4. Configure
- In Calibre E-book Viewer → **Read Aloud → Configure**, select **Neural engine** and an American English voice (e.g., **Heart**).
- To adjust server IP/port/timeout: **Preferences → Plugins → Kokoro Pronunciations → Customize plugin**.

---

## Adding Custom Pronunciations

### Primary Server Dictionary (`C:\kokoro\pronunciations.json` on Windows)
Applies to **all clients** (Calibre, `spd-say`, etc.) and reloads live on every request without restarting Docker. Uses Misaki inline `[word](/phonemes/)` syntax (supports both single words and multi-word phrases for heteronyms):

```json
{
  "Oregon": "[Oregon](/ˈɔɹəɡən/)",
  "Los Angeles": "[Los Angeles](/lˌɔs ˈænʤələs/)",
  "lived": "[lived](/lˈɪvd/)",
  "lead pipe": "[lead](/lˈɛd/) pipe"
}
```

### Calibre Offline/CPU Fallback Dictionary (`~/.config/calibre/kokoro_pronunciations.json`)
Used only when the remote server is offline/disabled. Maps single words directly to Misaki phoneme strings (case variants are generated automatically by the plugin; restart `ebook-viewer` after editing):

```json
{
  "oregon": "ˈɔɹəɡən",
  "los": "lˌɔs",
  "angeles": "ˈænʤələs",
  "lived": "lˈɪvd"
}
```

---

## Misaki Phoneme Quick Reference

- **Primary stress:** `ˈ` (placed immediately before the stressed vowel, e.g., `lˈɪvd`)
- **Secondary stress:** `ˌ` (e.g., `lˌɔs`)
- **Common Vowels:**
  - `ɪ` = "ih" (*kit*)
  - `ɛ` = "eh" (*dress*)
  - `æ` = "aa" (*trap*)
  - `ɑ` = "ah" (*father*)
  - `ɔ` = "aw" (*thought*)
  - `ə` = "uh" (*schwa*)
  - `i` = "ee" (*fleece*)
  - `u` = "oo" (*goose*)
- **Diphthongs (Uppercase):**
  - `A` = "ay" (*face*)
  - `I` = "eye" (*price*)
  - `O` = "oh" (*goat*)
  - `W` = "ow" (*mouth*)
  - `Y` = "oy" (*choice*)
- **Common Consonants:** `ɹ` (r), `ʤ` (j/soft g), `ʧ` (ch), `ʃ` (sh), `ʒ` (zh), `θ` (thin), `ð` (this), `ŋ` (ng)

