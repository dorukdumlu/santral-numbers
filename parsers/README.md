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

## The version in the post

`readings.py` needs the words of the number and nothing else. On a whole turn it finds nothing in 92 of the 161, because
one other word is enough to stop it. `numbers_in.py` finds the number in the sentence first. Output:
[out/numbers_in.txt](../out/numbers_in.txt).

- On the 161 whole turns: one reading and it is right in 126, two readings with the right one among them in 12, a wrong
  number in 13, nothing in 10. In 6 of the 13 the wrong number has the right length.
- On the 1,597 turns without a long number it finds one in 3, and never two readings. The price range that is left out
  ("bir iki yüz üç yüz lira") does give two, a false question.
- It drops fillers ("eee") and an ellipsis, so "yirmi, eee, dört" keeps both readings. It splits glued words
  ("yirmidört"). It skips a number with "bin" (thousand). It knows the endings of "üçtü" and "altıymış" but not
  "üçü", which turns the last digit into 0. It joins across a full stop, so "Bir dakika" after a number adds a 1.
- In all 72,000 pairs only two neighbouring digits differ. `read_back()` says a reading digit by digit, and all 144,000
  numbers then have one reading.
- The greedy reading comes first. In the 12 turns it is right in 9, and the second one is right in the other 3.
- After 0530 or 0540, 800 of the 900 groups from 100 to 999 fit two mobile numbers. After 0532 to 0539 and 0542 to 0549 it is
  the 100 groups from 100 to 199. After 0531 and 0541 it is none.

On the words of Speechmatics, which I had not looked at before, 23 turns have more than one reading and the right number is
one of them in 15: the greedy one in 12, the second in 3. In the other 8 none is right.

`repeats.py` looks for a long number that the same caller says again later in the call. Output:
[out/repeats.txt](../out/repeats.txt). 19 pairs in 14 calls, some of them amounts. 14 have the same words and 5 have other words.

I changed the function after I had seen Deepgram's turns, so the counts describe them and test nothing.

## Other languages

`languages.py` counts the same thing from grammar rules: 17.8% in Turkish and Korean, 14.4% in French, 14.2% in Italian,
none in Spanish or English with "hundred". Output: [out/languages.txt](../out/languages.txt). num2words 0.5.14 gives 17.8%,
11.0%, 13.8% and none. French is lower there because it writes the silent s of "deux cents". These are rules, not calls.

## How to choose between two readings

`choose.py` takes the 12 turns that Deepgram's words leave open and applies each way to choose. Output:
[out/choose.txt](../out/choose.txt). I wrote it after I had seen the turns, so it describes them and tests nothing.

- The longer reading is right in 9 of 12. The reading with the longer pause is right in 10, wrong in 1, too close in 1.
- The reading that another recognizer wrote in digits: ElevenLabs right in 12, Gemini in 11 with 1 unclear, Soniox in 11
  with 1 wrong. Whisper, AssemblyAI and OpenAI chose no wrong one, but they wrote words or something else in 3 or 4 turns.
- The 12 turns hold 8 different numbers, so this does not rank the recognizers.
- Asking the caller means one more question in 12 of the 161 turns with a long number, 7.5%.
