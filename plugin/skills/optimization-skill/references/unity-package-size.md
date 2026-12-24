# Unity package size

A short answer for size questions (包体大小) in any folder. The Unity pack owns the full table of 41 packages: invoke `qin-claude-unity-skill:unity-code-skill` and read its `references/package-size.md`. Update the numbers there first, then here.

Measured 2026-12-22 with Unity 6000.7.0f1 and URP 17.7.0. Values are MB (1,000,000 bytes).

| Player or added package | iOS IPA | Android APK | WebGL, Brotli |
| --- | ---: | ---: | ---: |
| Smallest 2D URP player, one sprite | 8.35 | 11.27 | 3.48 |
| Typical 2D features without game content, estimated | about 12 | about 15 | about 5 |
| Netcode for GameObjects | +9.58 | +11.66 | +4.50 |
| Purchasing (IAP) | +8.77 | +11.00 | +3.68 |
| Entities | +6.68 | +8.26 | +3.23 |
| Localization | +5.41 | +6.69 | +2.11 |
| Input System | +5.31 | +6.62 | +2.67 |
| UI Toolkit | +4.74 | +5.87 | +2.43 |
| Newtonsoft JSON | +4.25 | +5.27 | +1.67 |
| uGUI with TextMeshPro | +1.45 | +1.69 | +0.77 |
| Addressables | +1.34 | +1.61 | +0.38 |

Packages share code, so added sizes do not sum. Input System, Entities and Netcode include UI Toolkit. Localization and Purchasing include Newtonsoft JSON. Physics 2D, Tilemap, Animator, particles and audio each add less than 0.7 MB.

Measure the actual game before claiming a saving. Reducing a game's package belongs to `qin-claude-unity-skill:unity-performance-skill`.
