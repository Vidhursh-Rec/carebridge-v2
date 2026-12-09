// UI text for patient & family screens in EN / TA / HI.
// Doctor screens are English only. Drug names and doses are never in here.

export type Lang = "en" | "ta" | "hi";
export type Weight = "regular" | "semibold" | "bold";

export const LANGUAGES: { code: Lang; label: string }[] = [
  { code: "en", label: "English" },
  { code: "ta", label: "தமிழ்" },
  { code: "hi", label: "हिंदी" },
];

const FONTS: Record<Lang, Record<Weight, string>> = {
  en: { regular: "Inter_400Regular", semibold: "Inter_600SemiBold", bold: "Inter_700Bold" },
  ta: { regular: "NotoSansTamil_400Regular", semibold: "NotoSansTamil_600SemiBold", bold: "NotoSansTamil_700Bold" },
  hi: { regular: "NotoSansDevanagari_400Regular", semibold: "NotoSansDevanagari_600SemiBold", bold: "NotoSansDevanagari_700Bold" },
};

export function fontFor(lang: Lang, weight: Weight = "regular"): string {
  return FONTS[lang][weight];
}

const STRINGS = {
  tagline: {
    en: "Your discharge follow-up, step by step",
    ta: "உங்கள் டிஸ்சார்ஜ் பின்தொடர்தல், படிப்படியாக",
    hi: "आपका डिस्चार्ज फ़ॉलो-अप, कदम दर कदम",
  },
  chooseLanguage: { en: "Choose your language", ta: "உங்கள் மொழியைத் தேர்ந்தெடுக்கவும்", hi: "अपनी भाषा चुनें" },
  continue: { en: "Continue", ta: "தொடரவும்", hi: "आगे बढ़ें" },
  login: { en: "Log in", ta: "உள்நுழைக", hi: "लॉग इन करें" },
  logout: { en: "Log out", ta: "வெளியேறு", hi: "लॉग आउट" },
  patient: { en: "Patient", ta: "நோயாளி", hi: "मरीज़" },
  family: { en: "Family", ta: "குடும்பம்", hi: "परिवार" },
  doctor: { en: "Doctor", ta: "மருத்துவர்", hi: "डॉक्टर" },
  yourName: { en: "Your name", ta: "உங்கள் பெயர்", hi: "आपका नाम" },
  phone: { en: "Phone number", ta: "தொலைபேசி எண்", hi: "फ़ोन नंबर" },
  password: { en: "Password", ta: "கடவுச்சொல்", hi: "पासवर्ड" },
  doctorId: { en: "Doctor ID", ta: "மருத்துவர் ID", hi: "डॉक्टर ID" },
  fillAll: { en: "Please fill in all fields.", ta: "எல்லா விவரங்களையும் நிரப்பவும்.", hi: "कृपया सभी जानकारी भरें।" },
  loginFailed: {
    en: "Could not log in. Check the details and try again.",
    ta: "உள்நுழைய முடியவில்லை. விவரங்களைச் சரிபார்த்து மீண்டும் முயற்சிக்கவும்.",
    hi: "लॉग इन नहीं हो सका। विवरण जाँचकर फिर से कोशिश करें।",
  },
  networkError: {
    en: "Cannot reach the server. Check your internet connection.",
    ta: "சேவையகத்தை அணுக முடியவில்லை. இணைய இணைப்பைச் சரிபார்க்கவும்.",
    hi: "सर्वर से संपर्क नहीं हो सका। इंटरनेट कनेक्शन जाँचें।",
  },
  hello: { en: "Hello, {name}", ta: "வணக்கம், {name}", hi: "नमस्ते, {name}" },
  uploadTitle: {
    en: "Upload your discharge summary",
    ta: "உங்கள் டிஸ்சார்ஜ் சுருக்கத்தைப் பதிவேற்றவும்",
    hi: "अपना डिस्चार्ज सारांश अपलोड करें",
  },
  uploadTitleFamily: {
    en: "Upload the patient's discharge summary",
    ta: "நோயாளியின் டிஸ்சார்ஜ் சுருக்கத்தைப் பதிவேற்றவும்",
    hi: "मरीज़ का डिस्चार्ज सारांश अपलोड करें",
  },
  uploadHint: {
    en: "A photo, PDF or text file from the hospital.",
    ta: "மருத்துவமனை வழங்கிய புகைப்படம், PDF அல்லது உரை கோப்பு.",
    hi: "अस्पताल से मिली फ़ोटो, PDF या टेक्स्ट फ़ाइल।",
  },
  choosePhoto: { en: "Choose photo", ta: "புகைப்படத்தைத் தேர்ந்தெடுக்கவும்", hi: "फ़ोटो चुनें" },
  chooseFile: { en: "Choose PDF or text file", ta: "PDF அல்லது உரை கோப்பைத் தேர்ந்தெடுக்கவும்", hi: "PDF या टेक्स्ट फ़ाइल चुनें" },
  uploading: { en: "Uploading…", ta: "பதிவேற்றுகிறது…", hi: "अपलोड हो रहा है…" },
  uploadFailed: { en: "Upload failed. Please try again.", ta: "பதிவேற்றம் தோல்வியடைந்தது. மீண்டும் முயற்சிக்கவும்.", hi: "अपलोड नहीं हो सका। कृपया फिर से कोशिश करें।" },
  reading: { en: "Reading your document…", ta: "உங்கள் ஆவணத்தைப் படிக்கிறது…", hi: "आपका दस्तावेज़ पढ़ा जा रहा है…" },
  waitingTitle: {
    en: "Plan waiting for doctor review",
    ta: "திட்டம் மருத்துவரின் பரிசீலனைக்காக காத்திருக்கிறது",
    hi: "योजना डॉक्टर की समीक्षा की प्रतीक्षा में है",
  },
  waitingHint: {
    en: "Your reminders will appear here after the doctor approves.",
    ta: "மருத்துவர் ஒப்புதல் அளித்த பிறகு உங்கள் நினைவூட்டல்கள் இங்கே தோன்றும்.",
    hi: "डॉक्टर की मंज़ूरी के बाद आपके रिमाइंडर यहाँ दिखेंगे।",
  },
  rejectedTitle: { en: "Upload not accepted", ta: "பதிவேற்றம் ஏற்கப்படவில்லை", hi: "अपलोड स्वीकार नहीं हुआ" },
  uploadAgain: { en: "Upload again", ta: "மீண்டும் பதிவேற்றவும்", hi: "फिर से अपलोड करें" },
  approvedTitle: { en: "Plan active", ta: "திட்டம் செயலில் உள்ளது", hi: "योजना सक्रिय है" },
  approvedHint: {
    en: "Your doctor has approved your plan.",
    ta: "உங்கள் மருத்துவர் உங்கள் திட்டத்தை அங்கீகரித்துள்ளார்.",
    hi: "आपके डॉक्टर ने आपकी योजना मंज़ूर कर दी है।",
  },
  familyNoUpload: {
    en: "Waiting for the patient to upload the discharge summary.",
    ta: "நோயாளி டிஸ்சார்ஜ் சுருக்கத்தைப் பதிவேற்றக் காத்திருக்கிறது.",
    hi: "मरीज़ के डिस्चार्ज सारांश अपलोड करने की प्रतीक्षा है।",
  },
  // ---- Step 4: tabs, reminders, home
  tabHome: { en: "Home", ta: "முகப்பு", hi: "होम" },
  tabReminders: { en: "Reminders", ta: "நினைவூட்டல்கள்", hi: "रिमाइंडर" },
  tabMap: { en: "Map", ta: "வரைபடம்", hi: "नक्शा" },
  tabSettings: { en: "Settings", ta: "அமைப்புகள்", hi: "सेटिंग्स" },
  morning: { en: "Morning", ta: "காலை", hi: "सुबह" },
  afternoon: { en: "Afternoon", ta: "மதியம்", hi: "दोपहर" },
  night: { en: "Night", ta: "இரவு", hi: "रात" },
  pending: { en: "Pending", ta: "நிலுவையில்", hi: "बाकी" },
  completed: { en: "Completed", ta: "முடிந்தது", hi: "पूरा हुआ" },
  taken_late: { en: "Taken late", ta: "தாமதமாக எடுக்கப்பட்டது", hi: "देर से लिया" },
  missed: { en: "Missed", ta: "தவறியது", hi: "छूट गया" },
  markedBy: { en: "Marked by {name} ({role})", ta: "{name} ({role}) குறித்தார்", hi: "{name} ({role}) ने निशान लगाया" },
  warningSigns: { en: "Warning Signs", ta: "எச்சரிக்கை அறிகுறிகள்", hi: "चेतावनी के संकेत" },
  emergency: { en: "Emergency: {number}", ta: "அவசரம்: {number}", hi: "आपातकाल: {number}" },
  statusWaiting: { en: "Waiting for doctor", ta: "மருத்துவருக்காக காத்திருக்கிறது", hi: "डॉक्टर की प्रतीक्षा" },
  statusMissed: { en: "{n} tasks missed", ta: "{n} பணிகள் தவறவிடப்பட்டன", hi: "{n} काम छूट गए" },
  noReminders: { en: "No reminders today.", ta: "இன்று நினைவூட்டல்கள் இல்லை.", hi: "आज कोई रिमाइंडर नहीं।" },
  nothingDue: { en: "Nothing due on this day.", ta: "இந்த நாளில் எதுவும் இல்லை.", hi: "इस दिन कुछ नहीं है।" },
  dosesDue: { en: "{n} medicine doses", ta: "{n} மருந்து அளவுகள்", hi: "दवा की {n} खुराक" },
  appointment: { en: "Appointment", ta: "சந்திப்பு", hi: "अपॉइंटमेंट" },
  test: { en: "Test", ta: "பரிசோதனை", hi: "जाँच" },
  referral: { en: "Referral", ta: "பரிந்துரை", hi: "रेफ़रल" },
  viewOnly: { en: "View only", ta: "பார்வை மட்டும்", hi: "केवल देखने के लिए" },
  today: { en: "Today", ta: "இன்று", hi: "आज" },
  onlyToday: {
    en: "Only today's reminders can be changed.",
    ta: "இன்றைய நினைவூட்டல்களை மட்டுமே மாற்ற முடியும்.",
    hi: "केवल आज के रिमाइंडर बदले जा सकते हैं।",
  },
  language: { en: "Language", ta: "மொழி", hi: "भाषा" },
  saved: { en: "Saved", ta: "சேமிக்கப்பட்டது", hi: "सहेजा गया" },
  // ---- Step 6: read-aloud + pill photo
  readAloud: { en: "Read aloud", ta: "படித்துக் காட்டு", hi: "पढ़कर सुनाएँ" },
  voiceMissing: {
    en: "This phone has no voice for this language, so it was read in English. Add one in Settings › Accessibility › Spoken Content › Voices.",
    ta: "இந்த தொலைபேசியில் தமிழ் குரல் இல்லை, எனவே ஆங்கிலத்தில் படிக்கப்பட்டது. Settings › Accessibility › Spoken Content › Voices இல் சேர்க்கலாம்.",
    hi: "इस फ़ोन में हिंदी आवाज़ नहीं है, इसलिए अंग्रेज़ी में पढ़ा गया। Settings › Accessibility › Spoken Content › Voices में जोड़ सकते हैं।",
  },
  addPillPhoto: { en: "Add pill photo", ta: "மாத்திரை புகைப்படம் சேர்", hi: "गोली की फ़ोटो जोड़ें" },
  changePillPhoto: { en: "Change pill photo", ta: "மாத்திரை புகைப்படத்தை மாற்று", hi: "गोली की फ़ोटो बदलें" },
  pillPhotoHint: {
    en: "Photograph the pill with its strip so the patient can recognise it.",
    ta: "நோயாளி அடையாளம் காண, மாத்திரையை அதன் அட்டையுடன் புகைப்படம் எடுக்கவும்.",
    hi: "मरीज़ पहचान सके, इसलिए गोली को उसकी पट्टी के साथ फ़ोटो लें।",
  },
  takePhoto: { en: "Take photo", ta: "புகைப்படம் எடு", hi: "फ़ोटो लें" },
  fromGallery: { en: "Choose from gallery", ta: "கேலரியிலிருந்து தேர்வு செய்", hi: "गैलरी से चुनें" },
  pillColour: { en: "Pill colour", ta: "மாத்திரை நிறம்", hi: "गोली का रंग" },
  pillShape: { en: "Pill shape", ta: "மாத்திரை வடிவம்", hi: "गोली का आकार" },
  stripColour: { en: "Strip colour", ta: "அட்டை நிறம்", hi: "पट्टी का रंग" },
  save: { en: "Save", ta: "சேமி", hi: "सहेजें" },
  cancel: { en: "Cancel", ta: "ரத்து", hi: "रद्द करें" },
  photoBy: { en: "Photo by {name}", ta: "{name} சேர்த்த புகைப்படம்", hi: "{name} द्वारा फ़ोटो" },
  saveFailed: { en: "Could not save. Please try again.", ta: "சேமிக்க முடியவில்லை. மீண்டும் முயற்சிக்கவும்.", hi: "सहेजा नहीं जा सका। फिर से कोशिश करें।" },
  cameraDenied: {
    en: "Camera permission is needed to take a photo.",
    ta: "புகைப்படம் எடுக்க கேமரா அனுமதி தேவை.",
    hi: "फ़ोटो लेने के लिए कैमरे की अनुमति चाहिए।",
  },
  addPhotoOrColour: {
    en: "Add a photo or choose a colour.",
    ta: "புகைப்படம் சேர்க்கவும் அல்லது நிறத்தைத் தேர்ந்தெடுக்கவும்.",
    hi: "फ़ोटो जोड़ें या रंग चुनें।",
  },
  // ---- Step 7: provider map
  all: { en: "All", ta: "அனைத்தும்", hi: "सभी" },
  disclaimer: {
    en: "Suggested location. Please confirm before visiting.",
    ta: "பரிந்துரைக்கப்பட்ட இடம். செல்வதற்கு முன் உறுதிப்படுத்தவும்.",
    hi: "सुझाया गया स्थान। जाने से पहले पुष्टि करें।",
  },
  openInMaps: { en: "Open in Maps", ta: "வரைபடத்தில் திற", hi: "मैप में खोलें" },
  call: { en: "Call", ta: "அழை", hi: "कॉल करें" },
  namedInSummary: { en: "Named in your summary", ta: "உங்கள் சுருக்கத்தில் குறிப்பிடப்பட்டது", hi: "आपके सारांश में लिखा है" },
  kmAway: { en: "{km} km away", ta: "{km} கி.மீ தொலைவில்", hi: "{km} कि.मी. दूर" },
  noProviders: { en: "No providers found nearby.", ta: "அருகில் எவரும் கிடைக்கவில்லை.", hi: "पास में कोई नहीं मिला।" },
  individual_doctor: { en: "Doctor", ta: "மருத்துவர்", hi: "डॉक्टर" },
  hospital: { en: "Hospital", ta: "மருத்துவமனை", hi: "अस्पताल" },
  lab: { en: "Lab", ta: "ஆய்வகம்", hi: "लैब" },
  // ---- Step 5: dose reminder (patient's phone)
  doseReminder: { en: "{slot} dose · {time}", ta: "{slot} மருந்து · {time}", hi: "{slot} की खुराक · {time}" },
  deskWillFix: {
    en: "The hospital desk will check the summary and upload it again.",
    ta: "மருத்துவமனை மேசை சுருக்கத்தைச் சரிபார்த்து மீண்டும் பதிவேற்றும்.",
    hi: "अस्पताल डेस्क सारांश जाँचकर फिर से अपलोड करेगा।",
  },
  noSummaryYet: {
    en: "The hospital has not uploaded your discharge summary yet.",
    ta: "மருத்துவமனை இன்னும் உங்கள் டிஸ்சார்ஜ் சுருக்கத்தைப் பதிவேற்றவில்லை.",
    hi: "अस्पताल ने अभी आपका डिस्चार्ज सारांश अपलोड नहीं किया है।",
  },
  hospitals: { en: "Hospitals", ta: "மருத்துவமனைகள்", hi: "अस्पताल" },
  clinics: { en: "Clinics", ta: "கிளினிக்குகள்", hi: "क्लिनिक" },
  pharmacies: { en: "Pharmacies", ta: "மருந்தகங்கள்", hi: "फ़ार्मेसी" },
  labs: { en: "Labs", ta: "ஆய்வகங்கள்", hi: "लैब" },
  clinic: { en: "Clinic", ta: "கிளினிக்", hi: "क्लिनिक" },
  pharmacy: { en: "Pharmacy", ta: "மருந்தகம்", hi: "फ़ार्मेसी" },
  findingNearby: { en: "Finding places near you…", ta: "உங்கள் அருகிலுள்ள இடங்களைத் தேடுகிறது…", hi: "आपके पास की जगहें ढूँढ रहे हैं…" },
  liveSource: { en: "{brand} near you · OpenStreetMap", ta: "உங்கள் அருகில் {brand} · OpenStreetMap", hi: "आपके पास {brand} · OpenStreetMap" },
  demoSource: { en: "Demo list (live map unavailable)", ta: "மாதிரி பட்டியல் (நேரடி வரைபடம் இல்லை)", hi: "डेमो सूची (लाइव मैप उपलब्ध नहीं)" },
  noBrandNearby: {
    en: "No {brand} place within 10 km. Showing other places nearby.",
    ta: "10 கி.மீ-க்குள் {brand} இல்லை. அருகிலுள்ள மற்ற இடங்கள் காட்டப்படுகின்றன.",
    hi: "10 किमी में कोई {brand} नहीं। पास की दूसरी जगहें दिखा रहे हैं।",
  },
  goodMorning: { en: "Good morning, {name}", ta: "காலை வணக்கம், {name}", hi: "सुप्रभात, {name}" },
  goodAfternoon: { en: "Good afternoon, {name}", ta: "மதிய வணக்கம், {name}", hi: "नमस्ते, {name}" },
  goodEvening: { en: "Good evening, {name}", ta: "மாலை வணக்கம், {name}", hi: "शुभ संध्या, {name}" },
  todaySummary: {
    en: "Today: {meds} medicine doses and {visits} visits",
    ta: "இன்று: {meds} மருந்துகள், {visits} வருகைகள்",
    hi: "आज: {meds} खुराकें और {visits} मुलाक़ातें",
  },
  yourSchedule: { en: "Your schedule", ta: "உங்கள் அட்டவணை", hi: "आपका कार्यक्रम" },
  doseTaken: { en: "Dose taken", ta: "மருந்து எடுத்தேன்", hi: "खुराक ले ली" },
  undo: { en: "Undo", ta: "மாற்று", hi: "वापस लें" },
  markedByShort: { en: "Marked by {name}", ta: "{name} குறித்தார்", hi: "{name} ने निशान लगाया" },
  backToToday: { en: "Back to today", ta: "இன்றைக்குத் திரும்பு", hi: "आज पर लौटें" },
  showAllPlaces: { en: "Show all types", ta: "எல்லா வகைகளையும் காட்டு", hi: "सभी प्रकार दिखाएँ" },
  sosTitle: { en: "Emergency call", ta: "அவசர அழைப்பு", hi: "आपातकालीन कॉल" },
  sosBody: {
    en: "Call 112 for any emergency, or 108 for an ambulance.",
    ta: "எந்த அவசரத்துக்கும் 112, ஆம்புலன்ஸுக்கு 108 அழைக்கவும்.",
    hi: "किसी भी आपात स्थिति में 112, एम्बुलेंस के लिए 108 पर कॉल करें।",
  },
  sos112: { en: "Call 112 (Emergency)", ta: "112 அழை (அவசரம்)", hi: "112 पर कॉल (आपातकाल)" },
  sos108: { en: "Call 108 (Ambulance)", ta: "108 அழை (ஆம்புலன்ஸ்)", hi: "108 पर कॉल (एम्बुलेंस)" },
  promiseApproved: { en: "Your plan is checked and approved by your doctor", ta: "உங்கள் திட்டத்தை உங்கள் மருத்துவர் சரிபார்த்து ஒப்புதல் அளிக்கிறார்", hi: "आपकी योजना आपके डॉक्टर जाँचकर मंज़ूर करते हैं" },
  promiseReminders: { en: "Medicine reminders in your language", ta: "உங்கள் மொழியில் மருந்து நினைவூட்டல்கள்", hi: "आपकी भाषा में दवा की याद" },
  promiseFamily: { en: "Your family sees every dose and missed dose", ta: "ஒவ்வொரு மருந்தையும் தவறியதையும் உங்கள் குடும்பம் பார்க்கும்", hi: "हर खुराक और छूटी खुराक आपका परिवार देखता है" },
  loginTitle: { en: "Log in", ta: "உள்நுழைக", hi: "लॉग इन करें" },
  loginSubtitle: { en: "Welcome to CareBridge, your recovery after discharge.", ta: "CareBridge-க்கு வரவேற்கிறோம்: டிஸ்சார்ஜுக்குப் பிறகு உங்கள் மீட்பு.", hi: "CareBridge में आपका स्वागत है: डिस्चार्ज के बाद आपकी रिकवरी।" },
  mobileNumber: { en: "10-digit mobile number", ta: "10 இலக்க மொபைல் எண்", hi: "10 अंकों का मोबाइल नंबर" },
  requestOtp: { en: "Request OTP", ta: "OTP கேள்", hi: "OTP भेजें" },
  haveSheetLink: { en: "First time? Enter the code from your sheet", ta: "முதல் முறையா? தாளில் உள்ள குறியீட்டை உள்ளிடவும்", hi: "पहली बार? शीट का कोड डालें" },
  haveInviteLink: { en: "First time? Enter your invite code", ta: "முதல் முறையா? அழைப்புக் குறியீட்டை உள்ளிடவும்", hi: "पहली बार? इनवाइट कोड डालें" },
  haveAccountLink: { en: "Already registered? Use your number only", ta: "ஏற்கனவே பதிவு செய்தீர்களா? எண் மட்டும் போதும்", hi: "पहले से पंजीकृत? सिर्फ़ नंबर डालें" },
  otpSentTo: { en: "We sent a 6-digit code to", ta: "6 இலக்கக் குறியீட்டை அனுப்பினோம்:", hi: "हमने 6 अंकों का कोड भेजा है:" },
  noCode: { en: "Didn't get it?", ta: "கிடைக்கவில்லையா?", hi: "नहीं मिला?" },
  verifyNumber: { en: "Verify your number", ta: "உங்கள் எண்ணைச் சரிபார்க்கவும்", hi: "अपना नंबर सत्यापित करें" },
  resendCode: { en: "Resend code", ta: "குறியீட்டை மீண்டும் அனுப்பு", hi: "कोड दोबारा भेजें" },
  resendIn: { en: "Resend code in {s} s", ta: "{s} வினாடிகளில் மீண்டும் அனுப்பலாம்", hi: "{s} सेकंड में दोबारा भेजें" },
  codeFromSheet: { en: "Code from your discharge sheet", ta: "டிஸ்சார்ஜ் தாளிலிருந்து குறியீடு", hi: "डिस्चार्ज शीट से कोड" },
  codeFromInvite: { en: "Invite code from the patient", ta: "நோயாளியிடமிருந்து அழைப்புக் குறியீடு", hi: "मरीज़ का इनवाइट कोड" },
  // ---- V2: QR / phone + OTP login, family invites, consent
  firstTime: { en: "First time", ta: "முதல் முறை", hi: "पहली बार" },
  returning: { en: "I have an account", ta: "எனக்கு கணக்கு உள்ளது", hi: "मेरा खाता है" },
  sheetCode: { en: "Code on your discharge sheet", ta: "டிஸ்சார்ஜ் தாளில் உள்ள குறியீடு", hi: "डिस्चार्ज शीट पर लिखा कोड" },
  sheetCodeHint: {
    en: "Scan the QR code with your phone camera, or type the code printed under it.",
    ta: "தொலைபேசி கேமராவால் QR குறியீட்டை ஸ்கேன் செய்யவும், அல்லது அதன் கீழ் உள்ள குறியீட்டை உள்ளிடவும்.",
    hi: "फ़ोन के कैमरे से QR कोड स्कैन करें, या उसके नीचे छपा कोड लिखें।",
  },
  inviteCode: { en: "Invite code", ta: "அழைப்புக் குறியீடு", hi: "इनवाइट कोड" },
  inviteCodeHint: {
    en: "The patient sends this code on WhatsApp. It works once.",
    ta: "நோயாளி இந்தக் குறியீட்டை WhatsApp-இல் அனுப்புவார். ஒருமுறை மட்டுமே வேலை செய்யும்.",
    hi: "मरीज़ यह कोड WhatsApp पर भेजते हैं। यह एक बार ही चलता है।",
  },
  sendCode: { en: "Send code", ta: "குறியீட்டை அனுப்பு", hi: "कोड भेजें" },
  otpSent: { en: "We sent a 6-digit code to {phone}.", ta: "{phone} எண்ணுக்கு 6 இலக்கக் குறியீடு அனுப்பினோம்.", hi: "हमने {phone} पर 6 अंकों का कोड भेजा है।" },
  otpCode: { en: "6-digit code", ta: "6 இலக்கக் குறியீடு", hi: "6 अंकों का कोड" },
  verify: { en: "Verify", ta: "சரிபார்", hi: "पुष्टि करें" },
  back: { en: "Back", ta: "பின்செல்", hi: "वापस" },
  consentText: {
    en: "CareBridge will use your discharge plan, phone number and dose marks to send reminders and alert your family. Your hospital keeps this data. You can withdraw any time in Settings.",
    ta: "நினைவூட்டல்களை அனுப்பவும் உங்கள் குடும்பத்துக்குத் தெரிவிக்கவும் CareBridge உங்கள் டிஸ்சார்ஜ் திட்டம், தொலைபேசி எண் மற்றும் மருந்து குறிப்புகளைப் பயன்படுத்தும். இந்தத் தரவு உங்கள் மருத்துவமனையிடம் இருக்கும். அமைப்புகளில் எப்போது வேண்டுமானாலும் திரும்பப் பெறலாம்.",
    hi: "CareBridge रिमाइंडर भेजने और आपके परिवार को सूचित करने के लिए आपकी डिस्चार्ज योजना, फ़ोन नंबर और खुराक के निशान का उपयोग करेगा। यह डेटा आपके अस्पताल के पास रहता है। आप कभी भी सेटिंग्स में सहमति वापस ले सकते हैं।",
  },
  consentAgree: { en: "I agree", ta: "நான் ஒப்புக்கொள்கிறேன்", hi: "मैं सहमत हूँ" },
  consentNeeded: { en: "Please tick \"I agree\" to continue.", ta: "தொடர \"நான் ஒப்புக்கொள்கிறேன்\" என்பதைத் தேர்வு செய்யவும்.", hi: "आगे बढ़ने के लिए \"मैं सहमत हूँ\" चुनें।" },
  wrongOtp: { en: "That code is wrong or has expired.", ta: "குறியீடு தவறு அல்லது காலாவதியானது.", hi: "कोड गलत है या उसकी समय-सीमा खत्म हो गई है।" },
  locked: { en: "Too many tries. Please wait 15 minutes.", ta: "பல முறை முயன்றுவிட்டீர்கள். 15 நிமிடம் காத்திருக்கவும்.", hi: "बहुत बार कोशिश हुई। 15 मिनट रुकें।" },
  badSheetCode: { en: "This code is not valid. Ask the hospital desk for a new sheet.", ta: "இந்தக் குறியீடு செல்லாது. மருத்துவமனை மேசையில் புதிய தாளைக் கேளுங்கள்.", hi: "यह कोड मान्य नहीं है। अस्पताल डेस्क से नई शीट माँगें।" },
  badInvite: { en: "This invite is not valid. Ask the patient for a new one.", ta: "இந்த அழைப்பு செல்லாது. நோயாளியிடம் புதியதைக் கேளுங்கள்.", hi: "यह इनवाइट मान्य नहीं है। मरीज़ से नया माँगें।" },
  phoneTaken: { en: "This number is linked to another patient. Ask the hospital desk.", ta: "இந்த எண் வேறு நோயாளியுடன் இணைக்கப்பட்டுள்ளது. மருத்துவமனை மேசையைக் கேளுங்கள்.", hi: "यह नंबर किसी और मरीज़ से जुड़ा है। अस्पताल डेस्क से पूछें।" },
  staffId: { en: "Doctor ID", ta: "மருத்துவர் ID", hi: "डॉक्टर ID" },
  tabFamily: { en: "Family", ta: "குடும்பம்", hi: "परिवार" },
  inviteFamily: { en: "Invite family on WhatsApp", ta: "WhatsApp-இல் குடும்பத்தை அழைக்கவும்", hi: "WhatsApp पर परिवार को बुलाएँ" },
  inviteHelp: {
    en: "Each invite works once and expires in 48 hours. Family can mark doses and get missed-dose alerts.",
    ta: "ஒவ்வொரு அழைப்பும் ஒருமுறை மட்டுமே, 48 மணி நேரத்தில் காலாவதியாகும். குடும்பத்தினர் மருந்தைக் குறிக்கலாம், தவறிய மருந்து அறிவிப்புகளைப் பெறலாம்.",
    hi: "हर इनवाइट एक बार चलता है और 48 घंटे में खत्म होता है। परिवार खुराक का निशान लगा सकता है और छूटी खुराक की सूचना पाता है।",
  },
  members: { en: "Family members", ta: "குடும்ப உறுப்பினர்கள்", hi: "परिवार के सदस्य" },
  noFamily: { en: "No family members yet.", ta: "இன்னும் குடும்ப உறுப்பினர்கள் இல்லை.", hi: "अभी कोई सदस्य नहीं।" },
  openInvites: { en: "Open invites", ta: "திறந்த அழைப்புகள்", hi: "खुले इनवाइट" },
  inviteOpenUntil: { en: "Open until {time}", ta: "{time} வரை திறந்திருக்கும்", hi: "{time} तक खुला" },
  cancelInvite: { en: "Cancel", ta: "ரத்து", hi: "रद्द करें" },
  remove: { en: "Remove", ta: "நீக்கு", hi: "हटाएँ" },
  removeConfirm: { en: "Remove {name}? Their access ends at once.", ta: "{name} அவர்களை நீக்கவா? அவர்களின் அணுகல் உடனே முடியும்.", hi: "{name} को हटाएँ? उनकी पहुँच तुरंत खत्म होगी।" },
  you: { en: "You", ta: "நீங்கள்", hi: "आप" },
  notYourMark: { en: "Only the person who marked it, or the patient, can undo this.", ta: "குறித்தவர் அல்லது நோயாளி மட்டுமே இதை மாற்ற முடியும்.", hi: "इसे केवल निशान लगाने वाला या मरीज़ ही बदल सकता है।" },
  privacy: { en: "Privacy", ta: "தனியுரிமை", hi: "गोपनीयता" },
  withdrawConsent: { en: "Withdraw consent and log out everywhere", ta: "ஒப்புதலைத் திரும்பப் பெற்று எல்லா இடத்திலும் வெளியேறு", hi: "सहमति वापस लें और हर जगह से लॉग आउट करें" },
  withdrawConfirm: {
    en: "You will be logged out on every phone. To use CareBridge again you need a new code from the hospital (patient) or a new invite (family).",
    ta: "எல்லா தொலைபேசிகளிலும் வெளியேற்றப்படுவீர்கள். மீண்டும் பயன்படுத்த மருத்துவமனையிடமிருந்து புதிய குறியீடு (நோயாளி) அல்லது புதிய அழைப்பு (குடும்பம்) தேவை.",
    hi: "आप हर फ़ोन से लॉग आउट हो जाएँगे। दोबारा उपयोग के लिए अस्पताल से नया कोड (मरीज़) या नया इनवाइट (परिवार) चाहिए।",
  },
} satisfies Record<string, Record<Lang, string>>;

export const MONTHS: Record<Lang, string[]> = {
  en: ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
  ta: ["ஜனவரி", "பிப்ரவரி", "மார்ச்", "ஏப்ரல்", "மே", "ஜூன்", "ஜூலை", "ஆகஸ்ட்", "செப்டம்பர்", "அக்டோபர்", "நவம்பர்", "டிசம்பர்"],
  hi: ["जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर"],
};

export const DAYS: Record<Lang, { long: string[]; short: string[] }> = {
  en: {
    long: ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"],
    short: ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"],
  },
  ta: {
    long: ["ஞாயிறு", "திங்கள்", "செவ்வாய்", "புதன்", "வியாழன்", "வெள்ளி", "சனி"],
    short: ["ஞா", "தி", "செ", "பு", "வி", "வெ", "ச"],
  },
  hi: {
    long: ["रविवार", "सोमवार", "मंगलवार", "बुधवार", "गुरुवार", "शुक्रवार", "शनिवार"],
    short: ["रवि", "सोम", "मंगल", "बुध", "गुरु", "शुक्र", "शनि"],
  },
};

/** "2026-10-22" -> "22 அக்டோபர் 2026" */
export function formatDateLang(lang: Lang, iso: string): string {
  const [y, m, d] = iso.slice(0, 10).split("-").map(Number);
  return `${d} ${MONTHS[lang][m - 1]} ${y}`;
}

/** "20:30" -> "8:30 PM" (times stay in digits in every language) */
export function formatTime12(hhmm: string): string {
  const [h, m] = hhmm.split(":").map(Number);
  return `${h % 12 || 12}:${String(m).padStart(2, "0")} ${h < 12 ? "AM" : "PM"}`;
}

export type StringKey = keyof typeof STRINGS;

export function translate(lang: Lang, key: StringKey, vars: Record<string, string> = {}): string {
  let text: string = STRINGS[key][lang] ?? STRINGS[key].en;
  for (const [k, v] of Object.entries(vars)) text = text.replace(`{${k}}`, v);
  return text;
}
