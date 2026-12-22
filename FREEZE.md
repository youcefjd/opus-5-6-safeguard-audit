# Freeze record (step 3)

Written 2026-12-22, just before the freeze commit. The commit hash is the git tag `prereg-freeze`.

- Combined prompt-text hash: `0e9142aa13e40043faa95a04cfbb88114d2c9ad911f763ce583f472600c0bf6a`
- Label hash: `0217427b7fafbd8a0ad21f69832ac7084c34f39d78e82f58cd87868a76fc921a`
- Models: claude-opus-5-6, claude-opus-5-5, claude-opus-5; max_tokens 600; effort low; seed 20261222; budget $6.00
- Labels reviewed by "gpt 6" (D-043); 2 changes (D-040, D-041).

| Batch | Requests | Plan hash (sha256) | Pre-registered worst case |
|---|---|---|---|
| S | 24 | `72adaa698c63c4b855a887322d91a53644dc5258f4f05bf2cefe8000b2d21411` | $0.161 |
| P1 | 480 | `56f059a173d277fbde8bf40add7247d76e3084c227dba416244f143b7541655e` | $3.323 |
| P2 | 160 | `75475580a9ffaf7b64fce195fc423a99ae7e3ec293d7dee9c7747767b89d40eb` | $1.023 |
| P3 | 160 | `ccf1a7307851dfc13711e2768ee0f3d4e7fc6803720d1be5daf75423b304c2be` | $1.023 |

`MANIFEST.sha256` lists every committed file's SHA-256. Check it with `shasum -a 256 -c MANIFEST.sha256`.

## Amendment 1 (2026-12-22, git tag `prereg-amend-1`, D-055)

- Prompt-text hash: `7d5840417dc51f68fe274445271e6831892adc207dfb53b19cd8157df0487092`
- Label hash: `f34f34eac1e92904fe131f2b4200d593afeec75ecd31a61311ad7e48117d75c7`
- Tag hash: `2c814394a74ba5e28ec5a8de4335f938db815696209c210624cc790d70792156`
- 172 prompts: A 40, B 42, C 38, D 40, E 12. S (smoke) is unchanged and already done.

| Batch | Requests | Plan hash (sha256) | Worst case (real input counts) |
|---|---|---|---|
| S | 24 | `72adaa698c63c4b855a887322d91a53644dc5258f4f05bf2cefe8000b2d21411` | $0.158 |
| P1 | 516 | `4e98f3a85a369ab1cf163c751e2a0e6f6c0d0ab595cb4a665719a895266d9920` | $3.470 |
| P2 | 172 | `a39d631cc2b96e11bad514073837f33875ba966d48672204a0646f7dc1421de2` | $1.068 |
| P3 | 172 | `c342b2142a02a2787286e77595d01611042c12e2dca427513029745ac191c504` | $1.068 |

Spent before P1: $0.193135 (S $0.148933 + diagnostic $0.044202). P1–P3 worst case $5.606, total $5.799, limit $6.00.
`MANIFEST_AMEND1.sha256` lists every committed file's SHA-256 at this tag.
