# PRD verification checklist

Run these checks on the target Windows computer before calling the project complete.

- [ ] Confirm FFmpeg and FFprobe work from a new PowerShell window.
- [ ] Create a fresh account, sign in and sign out.
- [ ] Test MP3, WAV, M4A, MP4, OGG and FLAC uploads.
- [ ] Test one Tamil, one English and one mixed-language sample.
- [ ] Test a recording longer than 8 minutes and confirm chunk timestamps remain in order.
- [ ] Upload at least 3 files together; include one intentionally invalid/corrupt audio file and confirm later files still process.
- [ ] Check each successful recording has a separate PDF and TXT report with the required filename, report ID, date, duration, language and transcript.
- [ ] Inspect timestamps against the source audio.
- [ ] Review every flagged section manually. Flags are not calibrated confidence scores.
- [ ] Verify deletion removes the stored recording and associated report files.
- [ ] Test data separation with two local accounts.
- [ ] Build a reference transcript set for at least 10 languages plus one mixed-language sample; calculate WER/CER and language-detection accuracy.
- [ ] Measure processing time and cloud cost per audio minute if Groq fallback is used.
- [ ] Check local mode with network disabled after the model has downloaded.
- [ ] Review privacy, access control, backup and retention before any public deployment.

## Known remaining gaps

- Speaker diarization/labels are not implemented; the current engines used by this application do not provide speaker identities here.
- The review markers are heuristic/model-metadata indicators, not a calibrated segment confidence score.
- No measured accuracy or cost result is included. These require representative recordings and human-checked reference transcripts.
- The project is a local prototype, not a hardened public multi-user service.
