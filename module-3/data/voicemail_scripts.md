# Voicemail scripts

Meridian's phone line records voicemails overnight. Part 3 turns these three scripts into audio
with gpt-4o-mini-tts (make_voicemails.py), then transcribes them back with gpt-4o-transcribe,
which is how you get real audio to work with without recording anything yourself.

## voicemail_0412 — pt-PT, booking change
- voice: nova
- language: Portuguese (Portugal)
- text: Boa noite, fala a Ana Ferreira. Preciso de mudar a reserva MT-48213 para catorze de maio. O meu numero e o mais tres cinco um, nove um dois, tres quatro cinco, seis sete oito. Obrigada.

## voicemail_0413 — en-GB, damaged bag
- voice: alloy
- language: English (United Kingdom)
- text: Hello, this is James O'Neill. My suitcase arrived in Faro with a broken wheel last night. The report number is F A O one two three four five. Booking MT-60302. Please call me back.

## voicemail_0414 — de-DE, refund chase
- voice: echo
- language: German
- text: Guten Tag, hier ist Hans Weber. Ich warte seit zwanzig Tagen auf meine Rueckerstattung fuer die Buchung MT-51877. Bitte melden Sie sich bei mir.
