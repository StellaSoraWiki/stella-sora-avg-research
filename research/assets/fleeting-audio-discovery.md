# Fleeting Glimmers audio discovery

The local persistent installation contains `SoundBanks/AVG.bnk` (SHA-256 `9be0bf6eada70d22beeec3a1a18ea3e3538f371993af5f0ae3f3b5211b8a36f4`) and `Music_AVG.bnk`. Their version equivalence to the pinned Lua checkout is unverified. Original files were copied to `/tmp/ss-audio-scan` and were not modified.

The independent StellaSoraBot maps story event names to Wwise numerical event identifiers and uses wwiser and vgmstream. As an initial read-only experiment, wwiser v20250928 (`wwiser.pyz` SHA-256 `fdcb850ad19d827190a1eb137c2caa02c40671e15c379a6c9a477d2a5237bf53`) generated 594 TXTP descriptions from the copied AVG bank. It reported one missing Wwise bus and seven duplicate descriptions, and no `wwnames.db3` was supplied. These limitations can affect interpretation. The CLI was invoked directly because the upstream archive's normal entry point imports unavailable tkinter:

```sh
cd /tmp/ss-audio-scan
/usr/bin/python3 -c 'import sys; sys.path.insert(0,"/tmp/ss-audio-tools/wwiser.pyz"); from wwiser import wcli; sys.argv=["wwiser","--txtp","AVG.bnk"]; wcli.Cli().start()'
```

Generated descriptions were copied to `fleeting-audio-txtp/` for reproducibility of matching. Their relative bank paths point to the isolated scan layout and do not resolve in this project directory; they are metadata, not audio files. `tools/map_wwise_events.py` takes a story asset inventory and a directory of generated TXTP files, derives event IDs using the same non-cryptographic Wwise name mapping documented by StellaSoraBot, and reports all matching descriptions. For the requested slice, [the candidate manifest](fleeting-audio-candidates.json) finds five of six distinct sound-event names. `se_369_stop` has no generated playable description; this does not establish that the event is absent from the bank or game. Music states, bus configuration, random selection, looping, gain and event timing need further work.

```sh
/usr/bin/python3 tools/map_wwise_events.py --inventory research/stories/fleeting-asset-inventory.json --txtp-dir research/assets/fleeting-audio-txtp --output research/assets/fleeting-audio-candidates.json
```

## Candidate decoding

`tools/decode_wwise_candidates.py` copies the bank into a temporary directory, checks each unique description's hash, and runs vgmstream there. Using vgmstream release r2168 (Linux binary SHA-256 `e736da315053bf91796d01eca18b54cbcc2d5b328eecdaf15786e7838251f581`) decoded five candidates to WAV. [The output manifest](fleeting-audio-decoded/manifest.json) records file hashes, sample rates, channels and sample counts. Repeating the command produced an identical manifest and WAV hashes. The stop command has no unique TXTP and was skipped. This proves the candidate streams decode, not that the game plays the same selection, mix, gain or timing; no in-game audio comparison has been made.

```sh
/usr/bin/python3 tools/decode_wwise_candidates.py --manifest research/assets/fleeting-audio-candidates.json --bank /srv/StellaSora/Persistent_Store/SoundBanks/AVG.bnk --vgmstream /tmp/ss-audio-tools/vgmstream/vgmstream-cli --output-dir research/assets/fleeting-audio-decoded
```

## Music-state candidates

An isolated wwiser v20250928 run on `Music_AVG.bnk` (SHA-256 `481406afa17120a0c511506663634c57eb910e7d260549f8dd030595cd4364f0`) produced 168 descriptions; it reported three missing buses, 1,764 duplicate descriptions and potentially unused audio. The generated files are in `fleeting-music-txtp/`. The [music candidate manifest](fleeting-music-candidates.json) maps both requested state names to one generated description each and records the corresponding existing streamed media hashes: `m135` → `465474300.wem`, `m57` → `1051903838.wem`. This follows the filename state-ID approach documented by StellaSoraBot and does not prove runtime selection or mixing.

`tools/decode_wwise_music.py` verifies the candidate and media hashes, copies them into a temporary directory and decodes with vgmstream `-i` (ignore loop information). Both outputs and sample counts are recorded in [the decode manifest](fleeting-music-decoded/manifest.json); a second run produced identical hashes. The WAVs are reviewable candidate passes, not the game's looping arrangement, fades, bus gain or timed soundtrack. Original media are not modified.

```sh
/usr/bin/python3 tools/map_wwise_music_states.py --inventory research/stories/fleeting-asset-inventory.json --txtp-dir research/assets/fleeting-music-txtp --media-dir /srv/StellaSora/Persistent_Store/SoundBanks/Media --output research/assets/fleeting-music-candidates.json
/usr/bin/python3 tools/decode_wwise_music.py --manifest research/assets/fleeting-music-candidates.json --media-dir /srv/StellaSora/Persistent_Store/SoundBanks/Media --vgmstream /tmp/ss-audio-tools/vgmstream/vgmstream-cli --output-dir research/assets/fleeting-music-decoded
```

## Pre-roll sound candidates

The same event mapper now accepts `--preroll` and derives names from an evaluated pre-roll inventory. For the 356 rows before the requested Fleeting Glimmers start, it found 11 distinct type-0 sound names and TXTP candidates for 10. The reusable decoder now accepts an optional `--media-dir` for streamed WEM references; this enabled `se_024`, which references external media rather than just embedded bank data. Ten candidates decoded, including `se_369`, `se_433` and `se_071` immediately preceding the requested start. The remaining unmatched name is `se_024_stop`; lack of a playable TXTP does not establish event absence. Results and source hashes are in [candidate](fleeting-preroll-audio-candidates.json) and [decode](fleeting-preroll-audio-decoded/manifest.json) manifests. A second decode produced identical hashes, and the prior slice-only mapping remained byte-identical after the tool change.

These are resources potentially needed for pre-roll, not proof any sound is playing at the boundary. Playback depends on replayed events, stop commands, timings, user actions and Wwise behavior, all still unverified. Copying the event media into a temporary work area does not modify the installed files.

```sh
/usr/bin/python3 tools/map_wwise_events.py --preroll research/stories/fleeting-preroll-inventory.json --txtp-dir research/assets/fleeting-audio-txtp --output research/assets/fleeting-preroll-audio-candidates.json
/usr/bin/python3 tools/decode_wwise_candidates.py --manifest research/assets/fleeting-preroll-audio-candidates.json --bank /srv/StellaSora/Persistent_Store/SoundBanks/AVG.bnk --media-dir /srv/StellaSora/Persistent_Store/SoundBanks/Media --vgmstream /tmp/ss-audio-tools/vgmstream/vgmstream-cli --output-dir research/assets/fleeting-preroll-audio-decoded
```
