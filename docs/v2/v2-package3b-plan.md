# V2 Package 3b: habit design (after Package 4, offline mode)

Order agreed 2026-12-09: Package 4 (offline) → **3b** → Package 5 (APK + shipping).
Rule: these effects help a patient keep a habit they already want. Never pressure a health decision,
never sell. No scarcity, FOMO, sunk-cost or loss-threat streaks in patient-facing screens.

| # | Feature | Effects | Needs |
|---|---|---|---|
| 1 | 7-day adherence ring on home + family hub ("6 of 7 doses taken this week") | framing, endowed progress, curiosity gap | backend `/patient/adherence` (taken ÷ due, 7 days); same number on the doctor screen |
| 2 | Notification opens straight on the "Dose taken" button | loading the trigger | works with local notifications now; remote push only in the APK (Package 5) |
| 3 | Growing seedling: one leaf per full day of doses, gentle droop on a missed day, never dies | Tamagotchi, variable reward | 4–5 mascot poses from the logo kit |
| 4 | Monday "fresh start" card; yesterday's miss not shown first | fresh start, identity-based habits | copy in EN/TA/HI |
| 5 | First-login promise tick ("I'll take my medicines on time this week") | commitment and consistency | stored with the consent record |
| 6 | Small varied encouragement after a dose (sometimes, not always) | variable reward | 6–8 short lines per language, no medical advice |
| 7 | Family: "Marked by Priya" feed + "Care champion this week" | social proof, status, social currency | family-only, never compares patients |

## When do real notifications and tappable WhatsApp invites arrive?

| What | Works today (Expo Go, demo) | Fully works when |
|---|---|---|
| Patient dose reminders | local notifications on the phone | already |
| Missed-dose push to family | in-app check every minute (Expo Go has no remote push on Android) | **Package 5 APK** (Expo push in a real build) |
| Invite link opens the app | `http://<laptop>.nip.io:8000/l/join/…` page, same Wi-Fi only | **Package 5 APK + hosting**: an `https://` link (WhatsApp makes it tappable) on the hosted backend opens `carebridge://join?i=…` in the installed app, from any network |
| OTP by WhatsApp / SMS | printed in the backend terminal | real sender (WhatsApp Cloud API test number or Telegram bot) once the user provides credentials |
