from types import SimpleNamespace

class Tokenizer:
    def tokenize(self, value):
        # Deliberately small fixture vocabulary; production uses Janome 0.5.0.
        words = {"の": "助詞,連体化,", "は": "助詞,係助詞,", "で": "助詞,接続助詞,",
                 "お": "接頭詞,名詞接続,", "。": "記号,句点,", "#": "記号,一般,",
                 "を": "助詞,格助詞,", "急い": "動詞,自立,"}
        nouns = ["手洗い", "トイレ", "脱衣所", "勝手口", "下駄箱", "玄関", "靴箱", "物置", "ケース", "床", "浴室", "今日", "棚", "上", "居間", "机", "リビング", "収納", "ごみ箱"]
        words.update({word: "名詞,一般," for word in nouns})
        position = 0
        while position < len(value):
            word = next((word for word in sorted(words, key=len, reverse=True)
                         if value.startswith(word, position)), value[position])
            yield SimpleNamespace(surface=word, part_of_speech=words.get(word, "記号,一般,"), base_form=word)
            position += len(word)
