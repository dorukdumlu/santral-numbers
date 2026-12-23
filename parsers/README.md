# What open Turkish tools do with words that fit two numbers

"Yedi yüz yirmi dört yüz elli üç" is 720 453 or 724 153. `check.py` gives such words to three open tools. The output is
in [out/parsers.txt](../out/parsers.txt). I had seen some outputs before I wrote the script, so this describes the
tools. It is not a registered test.

- **damga 1.0.6** writes one number and gives no warning. When it writes a six-digit number out in words and reads its
  own words back, 91 of 1,000 come back as another number. All 91 are numbers whose words fit two numbers.
- On the words Deepgram wrote in the published calls, damga picks the wrong one in 4 of the 14 turns where two fit.
- A comma after the first group settles it in a customer number: "yedi yüz yirmi, dört yüz elli üç" gives 720, 453. In a
  phone number damga ignores the comma: "sıfır beş otuz, iki yüz yirmi üç kırk beş altmış yedi" gives 0532 123 45 67.
  With a full stop it gives 0530 223 45 67. Of the made-up mobile numbers, 49 needed the comma, and all 49 came
  back wrong with it.
- damga leaves a single "bir" as a word, so a number read digit by digit breaks: "4 8 2 bir 7 5 9 3".
- **tr-itn** (f225c35) leaves these words as they are. It also leaves the ones that fit only one number.
- **trnorm** (0c159ce) goes the other way, digits to words, to compare transcripts. 720 453 and 724 153 become the same
  words, so a word error rate computed after it cannot see this mistake.

The made-up mobile numbers use a list of prefixes I wrote down myself, each with the same chance.
