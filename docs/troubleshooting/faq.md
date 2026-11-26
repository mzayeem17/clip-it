# Frequently Asked Questions (FAQ) & Troubleshooting

### Q: Why is FFmpeg reporting an error during render?
**A:** Ensure FFmpeg was compiled with `--enable-libass`. Run `klipforge doctor` to verify your FFmpeg build flags and hardware encoder compatibility.

### Q: Does transcription require an internet connection?
**A:** No. KlipForge uses `faster-whisper` running locally on your CPU or GPU (via CTranslate2). Once model weights are cached, it functions 100% offline.

### Q: Why do my subtitles look clipped on TikTok or Instagram Reels?
**A:** Social platforms place UI overlays (like, comment, share, and audio name buttons) over the bottom 20% and right edge of the screen. KlipForge presets automatically enforce vertical margins (140px–180px from the bottom) to protect your text within platform safe-zones.

### Q: How do I change the caption colors or font?
**A:** You can select from 10 built-in presets using `--style <preset_name>` or customize any preset in `src/video_engine/captions/presets.py`.
