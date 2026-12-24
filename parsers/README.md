# What open Turkish tools do with words that fit two numbers

"Yedi yüz yirmi dört yüz elli üç" is 720 453 or 724 153. `check.py` gives such words to three open tools. The output is
in [out/parsers.txt](../out/parsers.txt). I had seen some outputs before I wrote the script, so this describes the
tools. It is not a registered test.

- **damga 1.0.6** writes one number and gives no warning. When it writes a six-digit number out in words and reads its
  own words back, 91 of 1,000 come back as another number. All 91 are numbers whose words fit two numbers.
- On the words Deepgram wrote in the published calls, damga picks the wrong one in 3 of the 20 turns where two fit.
- damga names this ambiguity in its changelog, as a known limitation: "the reading with fewer round groups wins".
- A comma after the first group settles it in a customer number: "yedi yüz yirmi, dört yüz elli üç" gives 720, 453. In a
  phone number damga ignores the comma: "sıfır beş otuz, iki yüz yirmi üç kırk beş altmış yedi" gives 0532 123 45 67.
  With a full stop it gives 0530 223 45 67. Of the made-up mobile numbers, 49 needed the comma, and all 49 came
  back wrong with it.
- damga leaves a single "bir" as a word on purpose, because it is usually the article "a". So a number read digit by digit breaks: "4 8 2 bir 7 5 9 3".
- **tr-itn** (f225c35) leaves these words as they are. It also leaves the ones that fit only one number.
- **trnorm** (0c159ce) goes the other way, digits to words, to compare transcripts. 720 453 and 724 153 become the same
  words, so a word error rate computed after it cannot see this mistake.

The made-up mobile numbers use a list of prefixes I wrote down myself, each with the same chance.

## A function that returns both

`readings.py` returns every way to read the words with the fewest groups. Output: [out/readings.txt](../out/readings.txt).

- For all 810,000 numbers of two three-digit groups it returns exactly the numbers that share the words. 144,000 of them
  (17.78%) share their words with another number.
- On the words Deepgram wrote in the 161 turns with a long number (without one price range), it gives more than one
  reading in 12. The right number is one of them in all 12.
- One reading can still be wrong. In the other 149 turns, 21 have another number than the caller said. Deepgram misheard
  most of them. In 7 the text has more number words next to the number, such as "sekiz hane" (eight digits) or "bin".
- Two readings always have the same number of digits, so a known length does not choose between them.
- It does not know "bin" (thousand), and it reads a comma or a full stop as the end of a group.

## How to choose between two readings

`choose.py` takes the 12 turns that Deepgram's words leave open and applies each way to choose. Output:
[out/choose.txt](../out/choose.txt). I wrote it after I had seen the turns, so it describes them and tests nothing.

- The longer reading is right in 9 of 12. The reading with the longer pause is right in 10, wrong in 1, too close in 1.
- The reading that another recognizer wrote in digits: ElevenLabs right in 12, Gemini in 11 with 1 unclear, Soniox in 11
  with 1 wrong. Whisper, AssemblyAI and OpenAI chose no wrong one, but they wrote words or something else in 3 or 4 turns.
- The 12 turns hold 8 different numbers, so this does not rank the recognizers.
- Asking the caller means one more question in 12 of the 161 turns with a long number, 7.5%.
